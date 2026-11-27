"""CLI tests using click's CliRunner (fast, in-process)."""

from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from contamcheck.cli.main import cli
from contamcheck.data import get_data_path

SAMPLE_BM = get_data_path("benchmarks", "mmlu_style_sample.json")


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_cli_group_lists_commands(runner):
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    for cmd in ("audit", "evaluate", "report", "demo"):
        assert cmd in result.output


def test_audit_flags_expected_examples(runner, tmp_path):
    out = tmp_path / "report.json"
    result = runner.invoke(cli, [
        "audit", SAMPLE_BM, "--backend", "simulator", "--model", "DemoModel",
        "--output", str(out),
    ])
    assert result.exit_code == 0, result.output
    assert "Flagged         : 5" in result.output
    assert "geo_q01" in result.output and "phy_q03" in result.output
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["flagged_count"] == 5
    assert data["benchmark_name"] == "mmlu_style_sample"
    assert len(data["verdicts"]) == 24


def test_audit_agents_override(runner):
    result = runner.invoke(cli, [
        "audit", SAMPLE_BM, "--agents", "n_gram,provenance",
    ])
    assert result.exit_code == 0, result.output
    assert "Agreement" in result.output


def test_audit_rejects_missing_benchmark(runner):
    result = runner.invoke(cli, ["audit", "no/such/file.json"])
    assert result.exit_code != 0


def test_audit_rejects_unknown_backend(runner):
    result = runner.invoke(cli, ["audit", SAMPLE_BM, "--backend", "nope"])
    assert result.exit_code != 0


def test_report_round_trip(runner, tmp_path):
    out = tmp_path / "report.json"
    runner.invoke(cli, ["audit", SAMPLE_BM, "--output", str(out)])
    result = runner.invoke(cli, ["report", str(out)])
    assert result.exit_code == 0, result.output
    assert "Benchmark : mmlu_style_sample" in result.output
    assert "contaminated" in result.output


def test_report_json_dump(runner, tmp_path):
    out = tmp_path / "report.json"
    runner.invoke(cli, ["audit", SAMPLE_BM, "--output", str(out)])
    result = runner.invoke(cli, ["report", str(out), "--json"])
    assert result.exit_code == 0
    parsed = json.loads(result.output)
    assert parsed["flagged_count"] == 5


def test_report_missing_file(runner):
    result = runner.invoke(cli, ["report", "nope.json"])
    assert result.exit_code != 0


def test_evaluate_single_run(runner):
    result = runner.invoke(cli, [
        "evaluate", "--examples", "15", "--contamination", "0.5",
    ])
    assert result.exit_code == 0, result.output
    assert "AUC-ROC=" in result.output
    assert "confusion:" in result.output


def test_evaluate_sweep(runner, tmp_path):
    out = tmp_path / "sweep.json"
    result = runner.invoke(cli, [
        "evaluate", "--sweep", "--examples", "12",
        "--fractions", "0.2,0.4", "--seeds", "1", "--output", str(out),
    ])
    assert result.exit_code == 0, result.output
    assert "fraction" in result.output
    assert "AUC-ROC" in result.output
    rows = json.loads(out.read_text(encoding="utf-8"))
    assert len(rows) == 2
    assert all(0.0 <= r["roc_auc"] <= 1.0 for r in rows)


def test_demo_runs(runner):
    result = runner.invoke(cli, ["demo"])
    assert result.exit_code == 0, result.output
    assert "ContamCheck demo" in result.output
    assert "precision=" in result.output
