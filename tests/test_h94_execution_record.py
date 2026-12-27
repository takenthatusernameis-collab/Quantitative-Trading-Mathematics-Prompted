"""Regression guard for the H94 execution record in ``HYPOTHESIS_SPEC.md``.

H94 was executed on 2026-11-10 and rejected 3/9, but the spec entry still said
"Execution pending" before this correction. These tests pin the recorded status,
the artifact-bound metrics, and the ``experiments.jsonl`` record so the gap cannot
return silently.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
ARTIFACT = ROOT / ".experiments" / "nf_runs" / "nf_20261105_14_credit_regime" / "summary.json"
CORPUS = ROOT / ".experiments" / "experiments.jsonl"


def _h94_section() -> str:
    text = SPEC.read_text()
    match = re.search(r"^## H94\b.*?^(?=## H95)", text, re.MULTILINE | re.DOTALL)
    assert match is not None, "H94 section not found in HYPOTHESIS_SPEC.md"
    return match.group(0)


def _summary() -> dict:
    return json.loads(ARTIFACT.read_text())


def test_h94_spec_records_executed_reject_not_pending():
    section = _h94_section()
    assert "Execution pending" not in section
    assert "EXECUTED" in section
    assert "REJECT (3/9)" in section
    assert str(ARTIFACT.relative_to(ROOT)) in section


def test_h94_spec_numbers_match_committed_artifact():
    section = _h94_section()
    summary = _summary()
    gates = summary["gate_eval_oos_val_test"]
    oos = gates["oos_metrics"]

    assert f"{oos['sharpe']:.4f}" in section
    assert f"{oos['profit_factor']:.4f}" in section
    assert f"{oos['max_drawdown']:.2%}" in section
    assert str(oos["trades"]) in section
    assert f"{gates['wf_stability']:.4f}" in section
    assert f"{gates['worst_regime_sharpe']:.4f}" in section
    assert f"{gates['benchmark_p']:.5f}" in section
    assert f"{gates['information_ratio']:.4f}" in section
    assert f"{gates['perturbation']['min_sharpe_ratio']:.4f}" in section
    assert f"{summary['selected']['train_wf_sharpe']:.4f}" in section

    buy_hold = gates["ablations"]["buy_hold_spy"]
    random_exposure = gates["ablations"]["random_exposure_matched"]
    assert (
        f"{buy_hold['sharpe']:.4f}/{buy_hold['profit_factor']:.4f}/DD "
        f"{buy_hold['max_drawdown']:.2%}"
    ) in section
    assert (
        f"{random_exposure['sharpe']:.4f}/{random_exposure['profit_factor']:.4f}/DD "
        f"{random_exposure['max_drawdown']:.2%}"
    ) in section

    assert summary["verdict"] == "REJECT"
    assert gates["gate_pass_count"] == 3


def test_h94_execution_record_matches_experiments_corpus():
    summary = _summary()
    gates = summary["gate_eval_oos_val_test"]
    artifact_rel = str(ARTIFACT.relative_to(ROOT))

    records = []
    for line in CORPUS.read_text().splitlines():
        if not line.strip() or "H94" not in line:
            continue
        record = json.loads(line)
        artifacts = record.get("artifacts", {}) or record.get("metadata", {}).get("artifacts", {})
        if artifact_rel in json.dumps(artifacts):
            records.append(record)

    assert records, "no experiments.jsonl execution record bound to the H94 artifact"
    metrics = records[-1]["metrics"]
    assert metrics["oos_sharpe"] == pytest.approx(gates["oos_metrics"]["sharpe"])
    assert metrics["oos_profit_factor"] == pytest.approx(gates["oos_metrics"]["profit_factor"])
    assert metrics["oos_max_drawdown"] == pytest.approx(gates["oos_metrics"]["max_drawdown"])
    assert metrics["oos_trades"] == pytest.approx(gates["oos_metrics"]["trades"])
    assert metrics["gate_pass_count"] == pytest.approx(gates["gate_pass_count"])


def test_h94_runner_and_focused_tests_exist():
    assert (ROOT / "run_nf_20261105_14_credit_regime.py").is_file()
    assert (ROOT / "tests" / "test_nf_20261105_14_credit_regime.py").is_file()
