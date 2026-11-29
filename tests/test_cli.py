from __future__ import annotations

import json

from cache_doctor.cli import main


def test_json_output_and_warning_exit(tmp_path, capsys):
    workflow = tmp_path / "ci.yml"
    workflow.write_text("""on: push\njobs:\n  build:\n    steps:\n      - uses: actions/cache@v4\n        with:\n          path: ~/.npm\n          key: npm-cache\n""", encoding="utf-8")
    code = main([str(workflow), "--format", "json"])
    output = json.loads(capsys.readouterr().out)
    assert code == 1
    assert output["findings"][0]["rule_id"] == "ACD001"


def test_error_threshold_does_not_fail_warning(tmp_path, capsys):
    workflow = tmp_path / "ci.yml"
    workflow.write_text("""on: push\njobs:\n  build:\n    steps:\n      - uses: actions/cache@v4\n        with:\n          path: ~/.npm\n          key: npm-cache\n""", encoding="utf-8")
    assert main([str(workflow), "--fail-on", "error"]) == 0
    capsys.readouterr()


def test_invalid_yaml_returns_input_error(tmp_path, capsys):
    workflow = tmp_path / "bad.yml"
    workflow.write_text("jobs: [", encoding="utf-8")
    assert main([str(workflow)]) == 2
    assert "invalid YAML" in capsys.readouterr().out


def test_sarif_output_has_sarif_schema(tmp_path, capsys):
    workflow = tmp_path / "ci.yml"
    workflow.write_text("on: push\njobs: {}\n", encoding="utf-8")
    assert main([str(workflow), "--format", "sarif"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["version"] == "2.1.0"
    assert report["runs"][0]["tool"]["driver"]["name"] == "Cache Doctor"


def test_oversized_workflow_is_rejected(tmp_path, capsys):
    workflow = tmp_path / "large.yml"
    workflow.write_bytes(b"#" + b"x" * (2 * 1024 * 1024))
    assert main([str(workflow), "--format", "json"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert "2 MiB analysis limit" in report["errors"][0]
