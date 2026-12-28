"""Regression guard for the H176/H177/H178 entries in HYPOTHESIS_SPEC.md.

These Cycle 90-92 executions each record a real REJECT verdict and a committed
``summary.json`` artifact, but no parametrized entry-status test bound their
status/gate tally or OOS metrics to that artifact. The tests fail closed if a
heading is removed, the committed artifact disappears, the recorded tally no
longer equals the artifact's ``gates_passed``/``gates_total``, or any spec-rounded
OOS Sharpe/PF/maxDD/trade number drifts from the artifact.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
ARTIFACTS = ROOT / ".experiments" / "nf_runs"

# hid -> committed artifact directory.
ENTRIES = {
    "H176": "nf_20261109_15_tax_loss_harvesting_20261110_025220",
    "H177": "nf_20261110_01_treasury_auction_20261110_050114",
    "H178": "nf_20261110_03_equity_pc_ratio_20261110_cycle92",
}

HEADING_RE = re.compile(r"(?m)^(#{1,3}) (?:Hypothesis )?(H\d+)(?: |:|$)")
RESULT_RE = re.compile(r"\*\*Result[^\n]*?\*\*.*?(?:\n\n|\Z)", re.S)
TALLY_RE = re.compile(r"REJECT \((\d+)/(\d+)")


def _section(hid: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    matches = list(HEADING_RE.finditer(text))
    starts = [m for m in matches if m.group(2) == hid]
    assert starts, f"{hid} section not found in HYPOTHESIS_SPEC.md"
    start = starts[0]
    end = len(text)
    for match in matches:
        if match.start() <= start.end():
            continue
        if match.group(1) == "##" or match.group(2) != hid:
            end = match.start()
            break
    return text[start.start() : end]


def _result_paragraph(hid: str, section: str) -> str:
    match = RESULT_RE.search(section)
    assert match is not None, f"no **Result** paragraph in the {hid} section"
    return match.group(0)


def _artifact(artifact: str) -> dict:
    path = ARTIFACTS / artifact / "summary.json"
    assert path.exists(), f"committed artifact missing: {path}"
    return json.loads(path.read_text())


@pytest.mark.parametrize("hid", sorted(ENTRIES))
def test_entry_status_matches_committed_artifact(hid: str):
    artifact = ENTRIES[hid]
    section = _section(hid)
    result = _result_paragraph(hid, section)

    assert "REJECT" in result, f"{hid} no longer records the real REJECT verdict"
    assert f".experiments/nf_runs/{artifact}/summary.json" in section, (
        f"{hid} does not cite its committed artifact"
    )

    tally = TALLY_RE.search(result)
    assert tally is not None, f"{hid} result paragraph missing a gate tally"
    passed, total = int(tally.group(1)), int(tally.group(2))

    summary = _artifact(artifact)
    assert summary["verdict"] == "REJECT"
    assert summary["gates_passed"] == passed, (
        f"{hid} spec tally {passed}/{total} != artifact gates_passed {summary['gates_passed']}"
    )
    if summary.get("gates_total") is not None:
        assert summary["gates_total"] == total

    oos = summary["oos_val_test"]
    expected = [
        f"{oos['sharpe']:.3f}",
        f"{oos['profit_factor']:.3f}",
        f"{oos['max_drawdown'] * 100:.2f}%",
        str(int(oos["trades"])),
    ]
    normalised = result.replace("\u2212", "-")
    for token in expected:
        assert token in normalised, (
            f"{hid} spec OOS metric {token!r} missing from the result paragraph"
        )
