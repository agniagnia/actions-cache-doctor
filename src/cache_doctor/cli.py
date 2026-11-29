"""Command-line interface."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from collections.abc import Sequence

from . import __version__
from .rules import scan_path


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cache-doctor", description="Find inefficient and risky GitHub Actions cache configuration.")
    parser.add_argument("path", nargs="?", default=".github/workflows", help="Workflow YAML file or directory (default: .github/workflows)")
    parser.add_argument("--format", choices=("text", "json", "sarif"), default="text", help="Output format")
    parser.add_argument("--fail-on", choices=("error", "warning", "never"), default="warning", help="Minimum severity that returns exit code 1")
    parser.add_argument("--version", action="version", version=f"cache-doctor {__version__}")
    return parser


def _sarif(findings: list[dict[str, object]]) -> dict[str, object]:
    rules = sorted({str(item["rule_id"]) for item in findings})
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "Cache Doctor", "informationUri": "https://github.com/agniagnia/actions-cache-doctor", "rules": [{"id": rule} for rule in rules]}},
            "results": [{
                "ruleId": item["rule_id"],
                "level": {"error": "error", "warning": "warning", "info": "note"}.get(str(item["severity"]), "warning"),
                "message": {"text": str(item["message"])},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": str(item["file"])}, **({"region": {"startLine": item["line"]}} if item.get("line") else {})}}],
                "properties": {key: item[key] for key in ("job", "step", "evidence", "recommendation", "reference") if item.get(key) is not None},
            } for item in findings],
        }],
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    target = Path(args.path)
    if not target.exists():
        print(f"cache-doctor: path does not exist: {target}", file=sys.stderr)
        return 2
    findings, errors = scan_path(target)
    serialized = [finding.to_dict() for finding in findings]
    if args.format == "json":
        print(json.dumps({"tool": "cache-doctor", "version": __version__, "findings": serialized, "errors": errors}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(_sarif(serialized), indent=2))
        for error in errors:
            print(f"cache-doctor: {error}", file=sys.stderr)
    else:
        if not findings and not errors:
            print("Cache Doctor: no cache findings.")
        for finding in findings:
            location = finding.file
            if finding.job:
                location += f" :: {finding.job}"
            if finding.step:
                location += f" :: {finding.step}"
            print(f"{finding.severity.upper():7} {finding.rule_id} {location}")
            print(f"         {finding.message}")
            if finding.evidence:
                print(f"         Evidence: {finding.evidence}")
            if finding.recommendation:
                print(f"         Fix: {finding.recommendation}")
        for error in errors:
            print(f"ERROR   ACD000 {error}")
    threshold = {"error": 2, "warning": 1, "never": 99}[args.fail_on]
    severity = {"error": 2, "warning": 1, "info": 0}
    failed = any(severity.get(f.severity, 0) >= threshold for f in findings) if threshold < 99 else False
    return 2 if errors else 1 if failed else 0
