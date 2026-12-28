"""Regression guard for the five spec entries added in Cycle 1176 (H189/H192/H193/H195/H196)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"

HIDS = ["H189", "H192", "H193", "H195", "H196"]


def test_five_headings_exist():
    text = SPEC.read_text()
    for hid in HIDS:
        assert f"## {hid}" in text, f"missing heading for {hid}"


def test_executed_gate_tallies_present():
    text = SPEC.read_text()
    for tally in ["REJECT (3/8)", "REJECT (3/8)", "REJECT (2/8)", "REJECT (3/8)"]:
        assert tally in text
    assert "data-blocked" in text
