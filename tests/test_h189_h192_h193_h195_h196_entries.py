"""Regression guard for the H189/H192/H193/H195/H196 entries in HYPOTHESIS_SPEC.md.

Cycle 1175 found that the spec has no ``## H<ID>`` headings for five hypotheses
that its own prose and AGENTS.md/register claim executed or data-blocked:
H189 (gross profitability, data-blocked), H192 (innovation intensity / R&D),
H193 (beta-sorted / betting-against-beta), H195 (price delay / Hou-Moskowitz) and
H196 (share turnover / liquidity). Their pre-registration text lives in the
runner docstrings and their results in the committed ``summary.json`` artifacts.

These tests fail closed if:
* any of the five headings is removed from HYPOTHESIS_SPEC.md;
* H189 stops documenting the 28/100 (CostOfRevenue) and 29/100 (CostOfGoodsSold)
  coverage block below the 40-name minimum (no artifact exists for H189);
* an executed entry's status no longer records the real REJECT verdict and gate
  tally, stops citing its committed artifact, or its spec-rounded OOS metrics
  drift from the committed ``summary.json``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
ARTIFACTS = ROOT / ".experiments" / "nf_runs"

HEADINGS = ["H189", "H192", "H193", "H195", "H196"]

# hid -> (committed artifact dir, gate tally, spec-rounded OOS metrics).
EXECUTED = {
    "H192": (
        "nf_20261121_02_innovation_intensity_20261121_174135",
        "3/8",
        ["0.4228", "1.0731", "-13.63%", "16181"],
    ),
    "H193": (
        "nf_20261121_03_bab_beta_20261121_184109",
        "3/8",
        ["-0.9774", "0.8476", "-52.09%", "12716"],
    ),
    "H195": (
        "nf_20261121_05_price_delay_20261121_214249",
        "2/8",
        ["0.0831", "1.0141", "-14.70%", "101"],
    ),
    "H196": (
        "nf_20261122_01_share_turnover_20261122_003934",
        "3/8",
        ["-0.7735", "0.8713", "-46.88%", "1907"],
    ),
}


def _section(hid: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(rf"(?m)^## {re.escape(hid)}\b", text)
    assert match is not None, f"{hid} section not found in HYPOTHESIS_SPEC.md"
    nxt = re.search(r"(?m)^##(?!#) ", text[match.end() :])
    end = match.end() + nxt.start() if nxt else len(text)
    return text[match.start() : end]


def _artifact(artifact: str) -> dict:
    path = ARTIFACTS / artifact / "summary.json"
    assert path.exists(), f"committed artifact missing: {path}"
    return json.loads(path.read_text())


@pytest.mark.parametrize("hid", HEADINGS)
def test_five_missing_headings_exist(hid: str):
    """Each of the five previously-unguarded hypotheses has a spec heading."""
    _section(hid)


def test_h189_documents_the_coverage_block():
    """H189 (data-blocked, no artifact) records the 28/29 coverage block."""
    section = _section("H189")
    normalised = section.replace("\u2212", "-")
    assert "data-blocked" in normalised.lower() or "not executed" in normalised.lower()
    assert "28/100" in normalised, "H189 must document the 28/100 CostOfRevenue block"
    assert "29/100" in normalised, "H189 must document the 29/100 CostOfGoodsSold block"
    assert "40-name minimum" in normalised, "H189 must record the 40-name minimum"
    assert "CostOfRevenue" in section and "CostOfGoodsSold" in section
    # No artifact exists for the data-blocked entry: a spurious citation must fail.
    assert ".experiments/nf_runs/" not in section


@pytest.mark.parametrize("hid", sorted(EXECUTED))
def test_executed_entry_matches_committed_artifact(hid: str):
    artifact, gates, metrics = EXECUTED[hid]
    section = _section(hid)

    assert "REJECT" in section, f"{hid} status no longer records the real REJECT verdict"
    assert gates in section, f"{hid} status missing the {gates} tally"
    assert f".experiments/nf_runs/{artifact}/summary.json" in section, (
        f"{hid} does not cite its committed artifact"
    )

    summary = _artifact(artifact)
    assert summary["verdict"] == "REJECT"
    assert summary["gates_passed"] == int(gates.split("/")[0])
    if summary.get("gates_total") is not None:
        assert f"{summary['gates_passed']}/{summary['gates_total']}" in section

    normalised = section.replace("\u2212", "-")
    for metric in metrics:
        assert metric in normalised, f"{hid} spec metric {metric!r} missing from section"
