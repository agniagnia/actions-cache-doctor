# Actions Cache Doctor

**A focused linter for GitHub Actions cache correctness, efficiency, and security.**

[![CI](https://github.com/agniagnia/actions-cache-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/agniagnia/actions-cache-doctor/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/actions-cache-doctor)](https://pypi.org/project/actions-cache-doctor/)
[![Python](https://img.shields.io/pypi/pyversions/actions-cache-doctor)](https://pypi.org/project/actions-cache-doctor/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Project status: alpha (0.1.0).** Rules are heuristic static analysis, not a proof that a workflow is safe or optimal. Review findings before changing a production pipeline.

## Why?

A cache key that ignores dependency lockfiles can keep restoring stale dependency state. Broad restore prefixes can put old build outputs back into a new build. Caching `.env`, `.npmrc`, `.ssh`, or `.git` can expose credentials to workflows that can read the cache. A release job that restores a cache can consume artifacts influenced by another workflow.

GitHub documents these cache behaviors and their security implications. Actions Cache Doctor focuses specifically on those cache decisions. It complements `actionlint` (workflow correctness) and `zizmor` (workflow security); it does not replace either.

## Install

```bash
python -m pip install actions-cache-doctor
```

Or run from source:

```bash
python -m pip install -e '.[dev]'
```

Requires Python 3.10 or newer.

## Quick start

```bash
# Scan the standard GitHub Actions workflow directory
cache-doctor

# Scan a single workflow
cache-doctor .github/workflows/release.yml

# Machine-readable output for CI or other tooling
cache-doctor .github/workflows --format json

# SARIF output for code-scanning ingestion
cache-doctor .github/workflows --format sarif > cache-doctor.sarif

# Fail only on errors (warnings remain visible)
cache-doctor .github/workflows --fail-on error

# Never fail based on findings (useful for report-only adoption)
cache-doctor .github/workflows --fail-on never
```

Exit codes:

| Code | Meaning |
|---:|---|
| `0` | No findings at or above the selected threshold |
| `1` | Findings meet the selected `--fail-on` threshold |
| `2` | Invalid input, unreadable file, or analysis error |

## Rules in v0.1

| Rule | Default severity | What it detects |
|---|---|---|
| `ACD001` | Warning | Dependency cache key does not visibly fingerprint a lockfile |
| `ACD002` | Warning | Build-output cache has a broad restore prefix that may restore stale artifacts |
| `ACD003` | Error | Cache path points at common credential-bearing files or directories |
| `ACD004` | Warning | Release/publish/deploy job restores a cache before artifact production or publication |
| `ACD005` | Warning | OS matrix cache key does not visibly partition by runner OS |
| `ACD006` | Warning | `node_modules` is cached directly rather than a package-manager download store |
| `ACD008` | Error | Low-trust trigger explicitly grants write-capable cache access via `cache-mode` |

Rules are intentionally conservative. The analyzer does not execute workflows, resolve GitHub expressions, download actions, inspect cache contents, or query GitHub. It may miss indirect caching performed by custom actions and may report a pattern that is safe in a particular repository. Suppressions and configurable policy profiles are planned, not implemented in this alpha.

## Example

Input:

```yaml
name: Build
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/cache@v4
        with:
          path: .env
          key: app-cache
```

Example finding:

```text
ERROR   ACD003 .github/workflows/ci.yml :: build :: actions/cache@v4
         Cache path may contain environment files.
         Evidence: .env
         Fix: Do not cache credential-bearing paths. Cache only reproducible, non-sensitive package or build data.
```

## What it analyzes

- Explicit `actions/cache`, `actions/cache/restore`, and `actions/cache/save` steps.
- Built-in caching options on common setup actions, including Node, Python, Java, Go, .NET, Ruby, pnpm, and Rust.
- Workflow and job-level `cache-mode` declarations.
- Release/publishing jobs identified by job names and common publishing steps.
- Dependency lockfile fingerprints, OS matrices, restore prefixes, and sensitive cache paths.

## Security and privacy

- Runs locally; no network calls, telemetry, or uploads.
- Does not evaluate expressions or execute workflow steps.
- Does not print secret values. Findings refer to path names and configuration strings only.
- Treat workflow files as untrusted input. The YAML parser uses `SafeLoader` and does not construct arbitrary Python objects.
- Static analysis is not a guarantee. Always review workflows and cache contents as potentially untrusted.

Please report security vulnerabilities privately using the process in [SECURITY.md](SECURITY.md), not in a public issue.

## Development

```bash
python -m pip install -e '.[dev]'
pytest
ruff check .
python -m build
```

## Roadmap

See [ROADMAP.md](ROADMAP.md). Near-term priorities include rule fixtures from real workflows, better source locations, configurable policies, composite/reusable workflow awareness, and additional cache action integrations.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md), follow the [Code of Conduct](CODE_OF_CONDUCT.md), and open an issue before large changes.

## License

MIT. See [LICENSE](LICENSE).

## Related tools and scope

This is not an empty category. The ecosystem includes `gha-cache-doctor`, a .NET CLI for GitHub Actions cache configuration, and `gha-doctor`, a broader diagnostics tool that can inspect recent job logs and cache hit rates. Cache Doctor takes a deliberately smaller, Python-native approach: an offline library and CLI that can be embedded in Python automation, run as a pre-commit hook, or invoked as a composite GitHub Action. It does not attempt to replace GitHub API-based diagnostics or general workflow linters.

If you already use one of those tools and it solves your problem, keep using it. The project needs to earn adoption through reliable rules, low false-positive rates, and integrations—not through claims that alternatives do not exist.
