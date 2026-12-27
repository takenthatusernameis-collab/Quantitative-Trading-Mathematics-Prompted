"""Regression guard for the H199/H200 correction amendments and the H201 record.

The seven detailed ``## H<id> execution result`` sections are covered by
``test_execution_result_records.py``.  This file guards the remaining recent
records:

* H199 and H200 each carry a current corrected verdict and a superseded,
  coverage-invalid artifact.  The spec must cite the corrected artifact as the
  current verdict, label the superseded artifact coverage-invalid/superseded,
  and the narrative numbers must match both committed ``summary.json`` files.
  The superseded artifacts must be degenerate (zero walk-forward Sharpe), which
  is the evidence that their OOS numbers were not selection-validated.
* H201 is a single header (no separate execution-result section); its tally and
  OOS/inverse/benchmark numbers must match its committed artifact.

These tests fail closed on a retargeted artifact, a stale tally, a coverage-invalid
artifact presented as current, or any OOS metric that drifts from the committed
artifact (tolerances only absorb the spec's rounding).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC_TEXT = (ROOT / "HYPOTHESIS_SPEC.md").read_text(encoding="utf-8")
ARTIFACTS = ROOT / ".experiments" / "nf_runs"

TOLERANCES = {"sharpe": 0.002, "pf": 0.002, "maxdd": 0.011, "trades": 0}


def _section(hid: str) -> str:
    match = re.search(rf"^## {re.escape(hid)}\b", SPEC_TEXT, re.MULTILINE)
    assert match is not None, f"{hid} section not found"
    nxt = re.search(r"^## ", SPEC_TEXT[match.end() :], re.MULTILINE)
    end = match.end() + nxt.start() if nxt else len(SPEC_TEXT)
    return SPEC_TEXT[match.start() : end]


def _current_verdict(section: str) -> str:
    marker = "Superseded execution verdict"
    idx = section.find(marker)
    assert idx != -1, "superseded verdict marker not found"
    return section[:idx]


def _num(text: str) -> float:
    return float(text.replace("\u2212", "-").replace(",", ""))


def _rounding_tolerance(token: str) -> float:
    decimals = len(token.split(".")[1]) if "." in token else 0
    return 0.5 * 10 ** (-decimals)


def _close(actual: float, expected: float, tolerance: float) -> bool:
    assert abs(actual - expected) <= tolerance, (
        f"actual={actual} expected={expected} tolerance={tolerance}"
    )
    return True


def _artifact(path_fragment: str) -> dict:
    matches = sorted(ARTIFACTS.glob(f"**/{path_fragment}/summary.json"))
    assert len(matches) == 1, f"expected one artifact for {path_fragment}, got {matches}"
    return json.loads(matches[0].read_text(encoding="utf-8"))


def _oos(summary: dict) -> dict[str, float]:
    oos = summary["oos_val_test"]
    return {
        "sharpe": float(oos["sharpe"]),
        "pf": float(oos["profit_factor"]),
        "maxdd": float(oos["max_drawdown"]) * 100.0,  # summary stores a fraction
        "trades": float(oos["trades"]),
    }


def _assert_oos_close(spec_metrics: dict[str, float], summary: dict) -> None:
    actual = _oos(summary)
    assert set(spec_metrics) == set(actual), (
        f"spec metrics {sorted(spec_metrics)} != artifact {sorted(actual)}"
    )
    for key, tolerance in TOLERANCES.items():
        _close(spec_metrics[key], actual[key], tolerance)


def _spec_oos_block(text: str) -> dict[str, float]:
    """Parse the correction note's ``OOS Val+Test Sharpe **x**, PF ..., maxDD ... , N trades``."""
    match = re.search(
        r"OOS Val\+Test Sharpe \*\*([+\u2212-]?[\d.]+)\*\*,\s*"
        r"PF\s*([\d.]+),\s*maxDD\s*([+\u2212-]?[\d.]+)%,\s*"
        r"([\d,]+)\s*trades",
        text,
    )
    assert match is not None, "no OOS Val+Test block found"
    return {
        "sharpe": _num(match.group(1)),
        "pf": _num(match.group(2)),
        "maxdd": _num(match.group(3)),
        "trades": float(match.group(4).replace(",", "")),
    }


def _spec_superseded_sharpe(text: str) -> float:
    match = re.search(r"OOS Sharpe \*\*([+\u2212-]?[\d.]+)\*\*", text)
    assert match is not None, "no superseded OOS Sharpe found"
    return _num(match.group(1))


def test_h199_current_verdict_cites_corrected_artifact_and_tally():
    section = _section("H199")
    current = _current_verdict(section)
    assert "nf_20261122_04_size_premium_h199_correction_20261226" in current
    assert "REJECT 4/8" in current
    assert "not the current verdict" in current
    # The superseded 12-frame artifact must not be presented as the current verdict.
    assert "nf_20261122_04_size_premium_20261123_004459" not in current


def test_h199_correction_numbers_match_corrected_artifact():
    section = _section("H199")
    current = _artifact("nf_20261122_04_size_premium_h199_correction_20261226")
    assert current["verdict"] == "REJECT"
    assert current["gates_passed"] == 4 and current["gates_total"] == 8
    assert _close(current["wf_train_sharpe"], 1.243013024519513, 1e-9)
    _assert_oos_close(_spec_oos_block(section), current)


def test_h199_superseded_artifact_is_labelled_and_degenerate():
    section = _section("H199")
    assert "nf_20261122_04_size_premium_20261123_004459" in section
    assert "coverage-invalid" in section
    assert "superseded" in section
    assert _spec_superseded_sharpe(section) == 0.529

    superseded = _artifact("nf_20261122_04_size_premium_20261123_004459")
    current = _artifact("nf_20261122_04_size_premium_h199_correction_20261226")
    assert superseded["verdict"] == "REJECT"
    assert superseded["gates_passed"] == 3 and superseded["gates_total"] == 8
    assert _close(_oos(superseded)["sharpe"], 0.529087900881749, 1e-9)
    # Coverage-invalid: the 12-frame grid degenerated to zero train Sharpe.
    assert float(superseded["wf_train_sharpe"]) == 0.0
    assert float(current["wf_train_sharpe"]) != 0.0


def test_h200_current_verdict_cites_corrected_artifact_and_tally():
    section = _section("H200")
    current = _current_verdict(section)
    assert "nf_20261125_01_institutional_flow_h200_correction_20261227" in current
    assert "REJECT 3/8" in current
    assert "not the current verdict" in current
    assert "nf_20261125_01_institutional_flow_20261125_071915" not in current


def test_h200_correction_numbers_match_corrected_artifact():
    section = _section("H200")
    current = _artifact("nf_20261125_01_institutional_flow_h200_correction_20261227")
    assert current["verdict"] == "REJECT"
    assert current["gates_passed"] == 3 and current["gates_total"] == 8
    assert _close(current["wf_train_sharpe"], -0.26688641614064734, 1e-9)
    _assert_oos_close(_spec_oos_block(section), current)


def test_h200_superseded_artifact_is_labelled_and_degenerate():
    section = _section("H200")
    assert "nf_20261125_01_institutional_flow_20261125_071915" in section
    assert "coverage-invalid" in section
    assert "superseded" in section
    assert _spec_superseded_sharpe(section) == -1.167

    superseded = _artifact("nf_20261125_01_institutional_flow_20261125_071915")
    current = _artifact("nf_20261125_01_institutional_flow_h200_correction_20261227")
    assert superseded["verdict"] == "REJECT"
    assert superseded["gates_passed"] == 2 and superseded["gates_total"] == 8
    assert _close(_oos(superseded)["sharpe"], -1.1667609335426967, 1e-9)
    # Coverage-invalid: every wf_train_sharpe grid value was exactly 0.0.
    assert float(superseded["wf_train_sharpe"]) == 0.0
    assert float(current["wf_train_sharpe"]) != 0.0


def test_h201_header_matches_committed_artifact():
    section = _section("H201")
    summary = _artifact("nf_20261125_02_short_interest_20261125_091617")
    assert "REJECT 4/8" in section
    assert "nf_20261125_02_short_interest_20261125_091617" in section
    assert summary["verdict"] == "REJECT"
    assert summary["gates_passed"] == 4 and summary["gates_total"] == 8

    oos = summary["oos_val_test"]
    assert _close(summary["train_selected_sharpe"], 0.3082455517850291, 1e-9)
    assert _close(float(oos["sharpe"]), 0.8125490614142483, 1e-9)
    assert _close(float(oos["profit_factor"]), 1.1537025275218846, 1e-9)
    assert _close(float(oos["max_drawdown"]) * 100.0, -9.84310259961857, 0.011)
    assert int(oos["trades"]) == 120
    assert _close(float(oos["worst_regime_rolling252_sharpe"]), -0.21148359299565336, 1e-9)
    assert _close(
        float(summary["ablations"]["inverse_signal_oos"]["sharpe"]),
        -0.8253921549786173,
        1e-9,
    )

    # The header's rounded narrative must match the artifact within its rounding.
    header_sharpe = re.search(r"OOS \(Val\+Test\) Sharpe ([+\u2212-]?[\d.]+)", section)
    assert header_sharpe is not None
    _close(_num(header_sharpe.group(1)), float(oos["sharpe"]), TOLERANCES["sharpe"])
    header_pf = re.search(r"PF ([\d.]+)", section)
    assert header_pf is not None
    _close(_num(header_pf.group(1)), float(oos["profit_factor"]), TOLERANCES["pf"])
    header_maxdd = re.search(r"maxDD ([+\u2212-]?[\d.]+)%", section)
    assert header_maxdd is not None
    _close(
        _num(header_maxdd.group(1)),
        float(oos["max_drawdown"]) * 100.0,
        _rounding_tolerance(header_maxdd.group(1)),
    )
    header_trades = re.search(r",\s*(\d[\d,]*)\s*trades", section)
    assert header_trades is not None
    assert int(header_trades.group(1).replace(",", "")) == int(oos["trades"])
    header_inverse = re.search(r"inverse anti-pressure OOS Sharpe ([+\u2212-]?[\d.]+)", section)
    assert header_inverse is not None
    _close(
        _num(header_inverse.group(1)),
        float(summary["ablations"]["inverse_signal_oos"]["sharpe"]),
        TOLERANCES["sharpe"],
    )

    benchmark = summary["benchmark_passive_equal_weight_long_oos"]
    header_bench = re.search(r"benchmark \+([+\u2212-]?[\d.]+)", section)
    assert header_bench is not None
    _close(_num(header_bench.group(1)), float(benchmark["sharpe"]), TOLERANCES["sharpe"])
    header_p = re.search(r"p=([\d.]+)", section)
    assert header_p is not None
    _close(_num(header_p.group(1)), float(summary["benchmark_pvalue_two_sided"]), 0.001)
    header_ir = re.search(r"IR ([+\u2212-]?[\d.]+)", section)
    assert header_ir is not None
    _close(
        _num(header_ir.group(1)),
        float(summary["information_ratio_vs_passive_equal_weight"]),
        TOLERANCES["sharpe"],
    )
