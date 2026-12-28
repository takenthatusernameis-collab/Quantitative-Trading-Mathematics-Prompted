"""Regression guard for the five H-IDs that previously had no ``## H<ID>`` entry."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"


def _section(hid: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(rf"(?m)^#{{1,3}} {re.escape(hid)}(?: |$)", text)
    assert match is not None, f"{hid} section not found"
    nxt = re.search(r"(?m)^##(?!#) ", text[match.end() :])
    end = match.end() + nxt.start() if nxt else len(text)
    return text[match.start() : end]


@pytest.mark.parametrize("hid", ["H189", "H192", "H193", "H195", "H196"])
def test_heading_exists(hid):
    assert _section(hid)


def test_h189_data_blocked():
    s = _section("H189")
    assert "data-blocked" in s
    assert "28/100" in s
    assert "29/100" in s


@pytest.mark.parametrize(
    "hid,metrics",
    [
        ("H192", ["0.4228", "1.0731", "−13.63%", "16181", "3/8"]),
        ("H193", ["−0.9774", "0.8476", "−52.09%", "12716", "3/8"]),
        ("H195", ["0.0831", "1.0141", "−14.70%", "101", "2/8"]),
        ("H196", ["−0.7735", "0.8713", "−46.88%", "1907", "3/8"]),
    ],
)
def test_executed_metrics(hid, metrics):
    s = _section(hid)
    for m in metrics:
        assert m in s, f"{hid} missing {m}"
