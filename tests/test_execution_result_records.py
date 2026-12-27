"""Regression guard for the seven detailed execution-result records.

Each ``## H<id> execution result`` section records a committed artifact, the
verdict/gate tally and the OOS (Val+Test) metrics.  These tests fail closed if
the narrative drifts away from the committed ``summary.json`` (a stale verdict,
a retargeted artifact, or silently edited OOS numbers), or if the referenced
artifact disappears.

The seven sections are H184, H185, H186, H187, H188, H194 and H197; they are
the entries that carry a full post-run narrative with an explicit OOS block.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC_TEXT = (ROOT / "HYPOTHESIS_SPEC.md").read_text(encoding="utf-8")
ARTIFACTS = ROOT / ".experiments" / "nf_runs"

HIDS = ("H184", "H185", "H186", "H187", "H188", "H194", "H197")

# Spec rounding is coarser than summary.json for Sharpe/PF (3 dp) and maxDD
# (2 dp in percent); trades are integers.  These tolerances bound the drift
# that legitimate rounding can produce.
TOLERANCES = {"sharpe": 0.002, "pf": 0.002, "maxdd": 0.011, "trades": 0}


def _section(hid: str) -> str:
    match = re.search(rf"^## {re.escape(hid)} execution result.*$", SPEC_TEXT, re.MULTILINE)
    assert match is not None, f"{hid} execution-result section not found"
    end = SPEC_TEXT.find("\n## ", match.end())
    return SPEC_TEXT[match.start() : end if end != -1 else len(SPEC_TEXT)]


def _num(text: str) -> float:
    return float(text.replace("\u2212", "-").replace(",", ""))


def _oos_block(section_text: str) -> str:
    match = re.search(
        r"OOS Val\+Test\.(.*?)(?=Val Sharpe|Test Sharpe|Full sample|\*\*Gates|Benchmark / ablations)",
        section_text,
        re.DOTALL,
    )
    assert match is not None, "no OOS Val+Test block found"
    return re.sub(r"\*\*", "", match.group(1))


def _spec_metrics(section_text: str) -> dict[str, float]:
    block = _oos_block(section_text)
    out: dict[str, float] = {}
    match = re.search(r"Sharpe\s*([+\u2212-]?[\d.]+)", block)
    if match:
        out["sharpe"] = _num(match.group(1))
    match = re.search(r"PF\s*([+\u2212-]?[\d.]+)", block)
    if match:
        out["pf"] = _num(match.group(1))
    match = re.search(r"maxDD\s*([+\u2212-]?[\d.]+)%", block)
    if match:
        out["maxdd"] = _num(match.group(1))
    match = re.search(r"trades\s*([\d,]+)", block)
    if match:
        out["trades"] = float(match.group(1).replace(",", ""))
    return out


def _artifact(section_text: str) -> dict:
    paths = re.findall(r"\.experiments/nf_runs/([A-Za-z0-9_\-]+)/summary\.json", section_text)
    assert paths, "no committed artifact referenced"
    path = ARTIFACTS / paths[0] / "summary.json"
    assert path.exists(), f"committed artifact missing: {path}"
    return json.loads(path.read_text())


def _summary_metrics(summary: dict) -> dict[str, float]:
    oos = summary["oos_val_test"]
    return {
        "sharpe": float(oos["sharpe"]),
        "pf": float(oos["profit_factor"]),
        "maxdd": float(oos["max_drawdown"]) * 100.0,  # summary stores a fraction; spec is percent
        "trades": float(oos["trades"]),
    }


@pytest.mark.parametrize("hid", HIDS)
def test_execution_result_section_matches_committed_artifact(hid: str):
    section = _section(hid)
    summary = _artifact(section)
    assert summary["verdict"] == "REJECT"
    header = re.search(r"REJECT \((\d+)/(\d+)\)", section)
    assert header is not None, "no REJECT (X/8) tally in section"
    assert int(header.group(1)) == summary["gates_passed"]
    assert int(header.group(2)) == summary["gates_total"]

    spec_metrics = _spec_metrics(section)
    summary_metrics = _summary_metrics(summary)
    assert set(spec_metrics) == set(summary_metrics), (
        f"{hid}: spec metrics {sorted(spec_metrics)} != artifact {sorted(summary_metrics)}"
    )
    for key, tolerance in TOLERANCES.items():
        assert abs(spec_metrics[key] - summary_metrics[key]) <= tolerance, (
            f"{hid}: {key} spec={spec_metrics[key]} artifact={summary_metrics[key]}"
        )
