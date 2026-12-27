"""Regression guard for stale pre-registration status text in ``HYPOTHESIS_SPEC.md``.

Four executed entries (H110, H113, H114, H179) still carried pre-registration
status wording ("PENDING EXECUTION" / "Not yet executed in this session") even
though each section records a real execution, an experiment ID and a committed
artifact. These tests enforce (a) no entry-level status line claims an execution
that did not happen and (b) the corrected statuses match the committed artifacts.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"

STALE_MARKERS = ("Not yet executed in this session", "PENDING EXECUTION")

# H-id, artifact, experiment ID (or artifact path when no experiment_id field),
# gates passed, and the spec metrics that must appear in the section.
ENTRIES = {
    "H110": (
        "nf_20261106_20_xly_xlp_consumer",
        "exp_2026-11-06T15-41-44-600009Z",
        "4/8",
        ["0.789", "1.151", "-8.20%", "1170"],
    ),
    "H113": (
        "nf_20261106_26_vix9d_vix_termstructure",
        "exp_2026-11-06T21-57-20-802037Z",
        "3/8",
        ["0.811", "1.152", "117"],
    ),
    "H114": (
        "nf_20261106_27_sphb_splv_style",
        "exp_2026-11-06T23-06-21-278809Z",
        "2/8",
        ["0.684", "1.130", "-17.00%", "412"],
    ),
    "H179": (
        "nf_20261110_06_short_interest_20261110_cycle93",
        ".experiments/nf_runs/nf_20261110_06_short_interest_20261110_cycle93/summary.json",
        "2/8",
        ["-0.449", "0.920", "-16.95%", "3437"],
    ),
}


def _section(hid: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(rf"^## {re.escape(hid)} \(.*?^(?=## )", text, re.MULTILINE | re.DOTALL)
    assert match is not None, f"{hid} section not found in HYPOTHESIS_SPEC.md"
    return match.group(0)


def _status_line(section: str) -> str:
    match = re.search(r"(?m)^\*\*Status:\*\*.*$", section)
    assert match is not None, "no **Status:** line in section"
    return match.group(0)


def _artifact(hid: str) -> dict:
    artifact, _, _, _ = ENTRIES[hid]
    return json.loads((ROOT / ".experiments" / "nf_runs" / artifact / "summary.json").read_text())


def _normalise(text: str) -> str:
    return text.replace("\u2212", "-")


def test_no_entry_status_claims_untracked_execution():
    text = SPEC.read_text(encoding="utf-8")
    sections = re.findall(r"(?m)^## (H\d+) \(.*$", text)
    seen: set[str] = set()
    for hid in sections:
        if hid in seen:
            continue
        seen.add(hid)
        section = re.search(
            rf"(?m)^## {re.escape(hid)} \(.*?^(?=## |\Z)", text, re.MULTILINE | re.DOTALL
        )
        assert section is not None, f"{hid} section not found"
        status_match = re.search(r"(?m)^\*\*Status:\*\*.*$", section.group(0))
        if status_match is None:
            continue  # amendment / non-hypothesis heading without a status line
        status = status_match.group(0)
        for marker in STALE_MARKERS:
            assert marker not in status, f"{hid} status still claims untracked execution: {status}"


@pytest.mark.parametrize("hid", sorted(ENTRIES))
def test_executed_entry_status_records_real_outcome(hid: str):
    artifact, experiment_id, gates, metrics = ENTRIES[hid]
    section = _section(hid)
    status = _status_line(section)

    assert "NOT YET" not in status.upper()
    assert f"REJECT ({gates})" in status
    assert experiment_id in status
    if artifact.startswith("nf_"):
        assert f".experiments/nf_runs/{artifact}/summary.json" in section

    summary = _artifact(hid)
    assert summary["verdict"] == "REJECT"
    if "passed_gates" in summary:
        assert summary["passed_gates"] == gates
    else:
        assert f"{summary['gates_passed']}/{summary['gates_total']}" == gates

    normalised = _normalise(section)
    for metric in metrics:
        assert metric in normalised, f"{hid} spec metric {metric!r} missing from section"
