from __future__ import annotations

from cache_doctor.rules import analyze_workflow
from cache_doctor.yamlutil import load_workflow


def scan(text: str):
    return analyze_workflow(load_workflow(text), ".github/workflows/ci.yml")


def ids(findings):
    return {finding.rule_id for finding in findings}


def test_on_key_is_preserved_and_low_trust_write_is_blocked():
    document = load_workflow("""
on:
  pull_request_target:
jobs:
  build:
    cache-mode: write
    steps: []
""")
    assert "on" in document
    assert True not in document
    assert "ACD008" in ids(analyze_workflow(document, "ci.yml"))


def test_dependency_cache_without_lockfile_fingerprint_warns():
    findings = scan("""
on: push
jobs:
  test:
    steps:
      - uses: actions/cache@v4
        with:
          path: ~/.npm
          key: npm-cache-${{ runner.os }}
""")
    assert "ACD001" in ids(findings)


def test_dependency_cache_with_lockfile_hash_is_clean_for_rule_001():
    findings = scan("""
on: push
jobs:
  test:
    steps:
      - uses: actions/cache@v4
        with:
          path: ~/.npm
          key: npm-${{ runner.os }}-${{ hashFiles('**/package-lock.json') }}
""")
    assert "ACD001" not in ids(findings)


def test_sensitive_cache_path_is_error():
    findings = scan("""
on: push
jobs:
  build:
    steps:
      - uses: actions/cache@v4
        with:
          path: |
            ~/.npm
            .env
          key: cache-${{ runner.os }}
""")
    assert "ACD003" in ids(findings)
    finding = next(f for f in findings if f.rule_id == "ACD003")
    assert ".env" in finding.evidence


def test_node_modules_cache_warns():
    findings = scan("""
on: push
jobs:
  build:
    steps:
      - uses: actions/cache@v4
        with:
          path: node_modules
          key: node-${{ hashFiles('**/package-lock.json') }}
""")
    assert "ACD006" in ids(findings)


def test_release_job_cache_restore_warns_but_lookup_only_does_not():
    base = """
on:
  push:
    tags: ['v*']
jobs:
  publish:
    steps:
      - uses: actions/cache/restore@v4
        with:
          path: ~/.cache/pip
          key: pip-${{ hashFiles('**/uv.lock') }}
          LOOKUP
      - run: python -m build && twine upload dist/*
"""
    assert "ACD004" in ids(scan(base.replace("LOOKUP", "")))
    assert "ACD004" not in ids(scan(base.replace("LOOKUP", "lookup-only: true")))


def test_build_cache_broad_restore_key_warns():
    findings = scan("""
on: push
jobs:
  build:
    steps:
      - uses: actions/cache@v4
        with:
          path: .next/cache
          key: next-${{ runner.os }}-${{ hashFiles('**/package-lock.json') }}
          restore-keys: |
            next-
""")
    assert "ACD002" in ids(findings)


def test_matrix_cache_should_include_runner_os():
    findings = scan("""
on: push
jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: pip-${{ hashFiles('**/requirements.txt') }}
""")
    assert "ACD005" in ids(findings)


def test_setup_node_cache_is_recognized():
    findings = scan("""
on: push
jobs:
  test:
    steps:
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
""")
    assert findings == []


def test_env_example_template_is_not_treated_as_secret():
    findings = scan("""
on: push
jobs:
  build:
    steps:
      - uses: actions/cache@v4
        with:
          path: .env.example
          key: example
""")
    assert "ACD003" not in ids(findings)


def test_docker_credentials_directory_is_sensitive():
    findings = scan("""
on: push
jobs:
  build:
    steps:
      - uses: actions/cache@v4
        with:
          path: ~/.docker
          key: docker
""")
    assert "ACD003" in ids(findings)


def test_setup_node_cache_false_is_not_treated_as_cache():
    findings = scan("""
on: push
jobs:
  test:
    steps:
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: false
""")
    assert findings == []


def test_save_only_action_is_not_flagged_as_release_cache_restore():
    findings = scan("""
on:
  push:
    tags: ['v*']
jobs:
  publish:
    steps:
      - uses: actions/cache/save@v4
        with:
          path: dist
          key: release-artifact
      - run: python -m build && twine upload dist/*
""")
    assert "ACD004" not in ids(findings)


def test_read_only_cache_mode_still_restores_and_warns_in_release_job():
    findings = scan("""
on:
  push:
    tags: ['v*']
jobs:
  publish:
    cache-mode: read
    steps:
      - uses: actions/cache/restore@v4
        with:
          path: ~/.cache/pip
          key: pip-${{ hashFiles('**/uv.lock') }}
      - run: python -m build && twine upload dist/*
""")
    assert "ACD004" in ids(findings)
