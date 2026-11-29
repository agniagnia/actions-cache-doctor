# Competitive landscape (initial research)

Research snapshot: 29 November 2026. Public search results are not a complete market census; capabilities and maintenance status should be rechecked before making comparative claims.

| Tool | Focus | Relationship |
|---|---|---|
| [gha-cache-doctor](https://github.com/Wezylnia/gha-cache-doctor) | .NET CLI for GitHub Actions cache configuration, weak keys, and missed dependency-cache opportunities | Direct alternative in the same problem area |
| [gha-doctor](https://github.com/linnea-bakshi/gha-doctor) | Broad GitHub Actions diagnostics including flaky jobs, wasted minutes, slow steps, and cache hit-rate sampling | Broader, GitHub-authenticated diagnostic tool |
| [actionlint](https://github.com/rhysd/actionlint) | GitHub Actions workflow syntax and static correctness | Complementary general workflow linter |
| [zizmor](https://github.com/zizmorcore/zizmor) | GitHub Actions security analysis | Complementary security-focused analyzer |

## Differentiation to validate

- Python-native package and importable API.
- Offline analysis; no GitHub token or network access required.
- Pre-commit and composite-action entry points.
- Narrow scope to cache-related policy and actionable findings.
- Machine-readable JSON and SARIF.

## Product risk

The direct overlap with `gha-cache-doctor` is material. This project should not claim to be the first cache linter. Adoption depends on whether Python-native embedding, a simpler install path, and useful rules are valuable to maintainers. If users prefer the existing tool, the correct outcome may be to contribute upstream rather than maintain a competing implementation.
