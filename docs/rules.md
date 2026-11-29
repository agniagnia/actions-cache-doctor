# Rule reference

## ACD001 — Dependency cache key has no visible lockfile fingerprint

A package-manager download cache is typically safe to reuse, but it should be invalidated when the resolved dependency set changes. The rule looks for common lockfile names in the explicit cache key. It does not prove that the lockfile path is correct or that the expression evaluates as expected.

**Suggested fix:** include a `hashFiles(...)` expression for the lockfile(s), plus relevant runtime/platform identity.

## ACD002 — Broad restore key for build output

GitHub restore keys use prefix matching. A broad fallback can restore a cache created from a different build input set. That may be acceptable for package download caches but risky for compiled output.

**Suggested fix:** use exact keys for build outputs, or carefully scope fallbacks to all relevant build inputs and toolchain identity.

## ACD003 — Credential-bearing path cached

The rule recognizes common credential paths such as `.env`, `.npmrc`, `.pypirc`, `.netrc`, `.ssh`, `.aws`, `.kube`, `.docker`, `.config/gh`, private SSH key names, and `.git` metadata.

**Suggested fix:** remove the path from the cache. Cache only reproducible, non-sensitive files. `.env.example`, `.env.sample`, `.env.template`, and `.env.dist` are treated as templates, not live credentials.

## ACD004 — Cache restored in a release job

Release, publish, and deploy jobs should be especially cautious about restored caches because cache contents can be influenced by other workflow runs. The rule uses job names and common publishing commands/actions as heuristics.

**Suggested fix:** build releases from a clean environment. If a cache is required, document the trust boundary and use an appropriate restore-disabled mode where supported.

## ACD005 — OS matrix key is not partitioned

A cache created on one operating system may not be valid on another. The rule checks for `runner.os` in an explicit cache key when the job declares an OS matrix.

**Suggested fix:** add `runner.os`, or explicitly enable cross-OS archives only when the cached content is portable.

## ACD006 — `node_modules` cached directly

Caching the installed `node_modules` tree can preserve stale or platform-specific state. A package-manager download cache plus a clean install is usually more reproducible.

**Suggested fix:** cache npm/pnpm/yarn's download store and use a lockfile-enforced install such as `npm ci`.

## ACD008 — Low-trust trigger grants write-capable cache mode

GitHub documents that explicitly granting write access on low-trust triggers can reintroduce cache-poisoning risk.

**Suggested fix:** keep low-trust jobs read-only and let a trusted push workflow populate the cache.

## Severity and false positives

Rules are heuristics. In particular, release-job detection and cache path classification are deliberately simple in v0.1. File an issue with a minimized, secret-free workflow if a finding is incorrect or a risky pattern is missed.
