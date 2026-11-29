"""Static checks for GitHub Actions cache configuration."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .models import Finding

LOCKFILE_RE = re.compile(
    r"(?:package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|"
    r"poetry\.lock|uv\.lock|Pipfile\.lock|requirements(?:-[^/ ]+)?\.txt|Cargo\.lock|"
    r"go\.sum|Gemfile\.lock|composer\.lock|packages\.lock\.json|pubspec\.lock)",
    re.IGNORECASE,
)
LOW_TRUST_TRIGGERS = {"pull_request_target", "issue_comment", "workflow_run"}
CACHE_ACTIONS = ("actions/cache",)


class WorkflowProblem(ValueError):
    """A workflow file could not be analyzed safely."""


def _string(value: Any) -> str:
    return value if isinstance(value, str) else "" if value is None else str(value)


def _as_lines(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    return [line.strip() for line in _string(value).splitlines() if line.strip()]


def _is_true(value: Any) -> bool:
    return value is True or (isinstance(value, str) and value.strip().lower() == "true")


def _is_enabled(value: Any) -> bool:
    if value is None or value is False:
        return False
    return _string(value).strip().lower() not in {"", "false", "off", "no", "0"}


def _uses_cache(step: dict[str, Any]) -> tuple[bool, str]:
    uses = _string(step.get("uses")).lower()
    if any(uses.startswith(prefix) for prefix in CACHE_ACTIONS):
        return True, "explicit-cache-action"
    if uses.startswith(("actions/setup-node@", "actions/setup-python@", "actions/setup-java@", "actions/setup-go@", "actions/setup-dotnet@", "actions/setup-ruby@", "ruby/setup-ruby@")):
        with_block = step.get("with") if isinstance(step.get("with"), dict) else {}
        enabled = _is_enabled(with_block.get("cache"))
        if uses.startswith(("actions/setup-node@", "actions/setup-python@", "actions/setup-java@", "actions/setup-go@", "actions/setup-dotnet@")):
            return enabled, "setup-action-cache"
        if uses.startswith(("actions/setup-ruby@", "ruby/setup-ruby@")):
            return _is_true(with_block.get("bundler-cache")), "setup-action-cache"
    if uses.startswith("pnpm/action-setup@"):
        with_block = step.get("with") if isinstance(step.get("with"), dict) else {}
        return _is_true(with_block.get("cache")), "setup-action-cache"
    if uses.startswith("swatinem/rust-cache@"):
        return True, "setup-action-cache"
    return False, ""


def _trigger_names(on_value: Any) -> set[str]:
    if isinstance(on_value, str):
        return {on_value}
    if isinstance(on_value, list):
        return {str(item) for item in on_value}
    if isinstance(on_value, dict):
        return {str(key) for key in on_value}
    return set()


def _is_release_job(job_id: str, job: dict[str, Any]) -> bool:
    label = f"{job_id} {_string(job.get('name'))}".lower()
    if re.search(r"\b(release|publish|deploy|distribution|upload-package)\b", label):
        return True
    for step in job.get("steps", []) if isinstance(job.get("steps"), list) else []:
        if not isinstance(step, dict):
            continue
        uses = _string(step.get("uses")).lower()
        run = _string(step.get("run")).lower()
        if any(token in uses for token in ("pypa/gh-action-pypi-publish", "softprops/action-gh-release", "ncipollo/release-action", "marvinpinto/action-automatic-releases")):
            return True
        if re.search(r"\b(npm publish|twine upload|cargo publish|goreleaser release|gh release create)\b", run):
            return True
    return False


def _sensitive_path(path: str) -> str | None:
    normalized = path.replace("\\", "/").strip().lower()
    if re.search(r"(^|/)\.env\.(?:example|sample|template|dist)$", normalized):
        return None
    patterns = (
        (r"(^|/)\.env(?:\.[^/]*)?$", "environment files"),
        (r"(^|/)\.npmrc$", "npm credentials/configuration"),
        (r"(^|/)\.pypirc$", "PyPI credentials"),
        (r"(^|/)\.netrc$", "network credentials"),
        (r"(^|/)\.ssh(?:/|$)", "SSH credentials"),
        (r"(^|/)\.aws(?:/|$)", "AWS credentials"),
        (r"(^|/)\.kube(?:/|$)", "Kubernetes credentials"),
        (r"(^|/)\.docker(?:/|$)", "Docker registry credentials"),
        (r"(^|/)\.config/gh(?:/|$)", "GitHub CLI credentials"),
        (r"(^|/)id_(?:rsa|ed25519|ecdsa)$", "private SSH keys"),
        (r"(^|/)\.git(?:/|$)", "Git metadata and potentially persisted checkout credentials"),
    )
    for pattern, label in patterns:
        if re.search(pattern, normalized):
            return label
    return None


def _path_is_build_output(path: str) -> bool:
    value = path.lower().replace("\\", "/")
    return any(token in value for token in ("dist/", "build/", ".next/cache", "target/", ".turbo", "coverage/", "out/"))


def _path_is_node_modules(path: str) -> bool:
    return "node_modules" in path.lower().replace("\\", "/")


def _cache_mode_is_write(value: Any) -> bool:
    return _string(value).strip().lower() in {"write", "write-only"}


def analyze_workflow(document: object, file: str) -> list[Finding]:
    if not isinstance(document, dict):
        raise WorkflowProblem("workflow root must be a YAML mapping")
    on_value = document.get("on", document.get(True))
    triggers = _trigger_names(on_value)
    low_trust = bool(triggers & LOW_TRUST_TRIGGERS)
    workflow_cache_mode = document.get("cache-mode")
    jobs = document.get("jobs")
    if not isinstance(jobs, dict):
        return []

    findings: list[Finding] = []
    for job_id, raw_job in jobs.items():
        if not isinstance(raw_job, dict):
            continue
        job_cache_mode = raw_job.get("cache-mode", workflow_cache_mode)
        if low_trust and _cache_mode_is_write(job_cache_mode):
            findings.append(Finding(
                "ACD008", "error",
                "A low-trust workflow trigger explicitly grants write-capable cache access.",
                file, job=str(job_id), evidence=f"triggers={','.join(sorted(triggers & LOW_TRUST_TRIGGERS))}; cache-mode={job_cache_mode}",
                recommendation="Remove the write-capable cache-mode override. Keep low-trust jobs read-only; move cache writes to a trusted push workflow.",
                reference="https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching",
            ))

        steps = raw_job.get("steps", [])
        if not isinstance(steps, list):
            continue
        release_job = _is_release_job(str(job_id), raw_job)
        matrix = raw_job.get("strategy", {}).get("matrix", {}) if isinstance(raw_job.get("strategy"), dict) else {}
        matrix_os = isinstance(matrix, dict) and "os" in matrix
        for index, step in enumerate(steps):
            if not isinstance(step, dict):
                continue
            is_cache, cache_kind = _uses_cache(step)
            if not is_cache:
                continue
            with_block = step.get("with") if isinstance(step.get("with"), dict) else {}
            uses = _string(step.get("uses"))
            step_name = _string(step.get("name")) or uses or f"step {index + 1}"
            paths = _as_lines(with_block.get("path"))
            key = _string(with_block.get("key"))
            restore_keys = _as_lines(with_block.get("restore-keys"))
            lookup_only = _is_true(with_block.get("lookup-only"))
            location = {"file": file, "job": str(job_id), "step": step_name}

            for path in paths:
                sensitive = _sensitive_path(path)
                if sensitive:
                    findings.append(Finding(
                        "ACD003", "error",
                        f"Cache path may contain {sensitive}.",
                        **location, evidence=path,
                        recommendation="Do not cache credential-bearing paths. Cache only reproducible, non-sensitive package or build data.",
                        reference="https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching",
                    ))
                if _path_is_node_modules(path):
                    findings.append(Finding(
                        "ACD006", "warning",
                        "The workflow caches node_modules directly.",
                        **location, evidence=path,
                        recommendation="Prefer caching the package manager download store and run a clean lockfile-based install (for example, npm ci).",
                        reference="https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching",
                    ))

            if cache_kind == "explicit-cache-action" and paths and key:
                package_cache = any(any(token in path.lower() for token in (".npm", ".cache/pip", "pip/cache", ".cache/pnpm", ".yarn", ".gradle", ".cargo/registry", "go/pkg/mod")) for path in paths)
                if package_cache and not LOCKFILE_RE.search(key):
                    findings.append(Finding(
                        "ACD001", "warning",
                        "Dependency cache key does not visibly include a lockfile fingerprint.",
                        **location, evidence=key,
                        recommendation="Include hashFiles(...) for the package manager lockfile(s) in the key so dependency changes invalidate the cache.",
                        reference="https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching",
                    ))
                if matrix_os and "runner.os" not in key and not _is_true(with_block.get("enableCrossOsArchive")):
                    findings.append(Finding(
                        "ACD005", "warning",
                        "The job uses an OS matrix but the cache key does not visibly partition by runner OS.",
                        **location, evidence=key,
                        recommendation="Add runner.os to the cache key, or explicitly enable cross-OS archives only when the cached content is portable.",
                        reference="https://github.com/actions/cache",
                    ))
                if any(_path_is_build_output(path) for path in paths) and restore_keys:
                    broad = [item for item in restore_keys if not LOCKFILE_RE.search(item) and "hashfiles(" not in item.lower()]
                    if broad:
                        findings.append(Finding(
                            "ACD002", "warning",
                            "Build-output cache uses a broad restore key that may restore stale artifacts.",
                            **location, evidence="; ".join(broad),
                            recommendation="Use exact keys for compiled outputs, or ensure fallback keys include all build inputs and toolchain identity.",
                            reference="https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching",
                        ))

            is_save_only = uses.lower().startswith("actions/cache/save@")
            if release_job and not lookup_only and not is_save_only and _string(job_cache_mode).lower() != "none":
                findings.append(Finding(
                    "ACD004", "warning",
                    "A release or publishing job restores a cache before producing or publishing an artifact.",
                    **location, evidence=uses or cache_kind,
                    recommendation="Prefer a clean release build without restored caches. If a cache action supports it, use lookup-only or disable cache access for the release job.",
                    reference="https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching",
                ))
    return findings


def scan_path(path: Path) -> tuple[list[Finding], list[str]]:
    """Scan one workflow file or all YAML workflows below a directory."""
    from .yamlutil import load_workflow

    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in {".yml", ".yaml"})
    all_findings: list[Finding] = []
    errors: list[str] = []
    for file_path in files:
        try:
            raw = file_path.read_bytes()
            if len(raw) > 2 * 1024 * 1024:
                errors.append(f"{file_path}: workflow exceeds the 2 MiB analysis limit")
                continue
            text = raw.decode("utf-8")
            document = load_workflow(text)
            all_findings.extend(analyze_workflow(document, str(file_path)))
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{file_path}: {exc}")
        except Exception as exc:  # YAML parser exceptions are implementation-specific.
            errors.append(f"{file_path}: invalid YAML ({exc})")
    return all_findings, errors
