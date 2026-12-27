"""Regression guard for executed-entry status records in ``HYPOTHESIS_SPEC.md``.

Four entries carry a real execution and a committed artifact but previously
kept stale pre-registration-only status text (H174, H175), had a dangling
"execution result recorded post-run below" forward reference with no record
(H191), or had no status line at all despite a full execution record (H198).
H168 additionally carried a bare ``PRE-REGISTERED`` entry heading followed by
a separate execution section.

These tests fail closed if a status line is reverted to pre-registration-only
wording, if the recorded artifact disappears, if the status/gate tally or OOS
metrics drift from the committed ``summary.json``, or if a bare pre-registration
heading is reintroduced for an H-ID that also has an execution section.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
ARTIFACTS = ROOT / ".experiments" / "nf_runs"

STALE_PREREGISTRATION = "Pre-registered; decision-ready before validation outcomes"
DANGLING_FORWARD_REF = "recorded post-run below"

# hid, committed artifact, spec gate tally, spec OOS metrics that must appear.
ENTRIES = {
    "H174": (
        "nf_20261109_26_etf_nav_arbitrage_20261109_234241",
        "2/8",
        ["0.074", "1.019", "-18.95%", "484"],
    ),
    "H175": (
        "nf_20261109_03_macro_regime_20261110_004316",
        "1/8",
        ["-0.005", "0.998", "-9.7%", "123"],
    ),
    "H191": (
        "nf_20261121_01_equity_value_20261121_144056",
        "4/8",
        ["0.853", "1.159", "-13.11%", "1430"],
    ),
    "H198": (
        "nf_20261122_03_sp500_membership_event_drift_20261122_181520",
        "1/8",
        ["0.166", "1.032", "-24.97%", "6869"],
    ),
}


def _section(hid: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(rf"(?m)^#{{1,3}} {re.escape(hid)}(?: | —|\(|:)", text)
    assert match is not None, f"{hid} section not found in HYPOTHESIS_SPEC.md"
    nxt = re.search(r"(?m)^#{1,3} ", text[match.end() :])
    end = match.end() + nxt.start() if nxt else len(text)
    return text[match.start() : end]


def _status_paragraph(section: str) -> str:
    match = re.search(r"(?s).*?\*\*Status:\*\*.*?(?:\n\n|\Z)", section)
    assert match is not None, "no **Status:** paragraph in section"
    return match.group(0)


def _h_id_sections() -> dict[str, list[str]]:
    """Map each H-ID to its sections in document order (first = primary entry)."""
    text = SPEC.read_text(encoding="utf-8")
    matches = list(re.finditer(r"(?m)^#{1,3} (H\d+)(?: |$)", text))
    out: dict[str, list[str]] = {}
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.setdefault(match.group(1), []).append(text[match.start() : end])
    return out


def _artifact(artifact: str) -> dict:
    path = ARTIFACTS / artifact / "summary.json"
    assert path.exists(), f"committed artifact missing: {path}"
    return json.loads(path.read_text())


@pytest.mark.parametrize("hid", sorted(ENTRIES))
def test_executed_entry_status_matches_committed_artifact(hid: str):
    artifact, gates, metrics = ENTRIES[hid]
    section = _section(hid)
    status = _status_paragraph(section)

    assert "REJECT" in status, f"{hid} status no longer records the real REJECT verdict"
    assert gates in status, f"{hid} status missing the {gates} tally"
    assert f".experiments/nf_runs/{artifact}/summary.json" in section, (
        f"{hid} does not cite its committed artifact"
    )

    summary = _artifact(artifact)
    assert summary["verdict"] == "REJECT"
    assert summary["gates_passed"] == int(gates.split("/")[0])
    if summary.get("gates_total") is not None:
        assert f"{summary['gates_passed']}/{summary['gates_total']}" in status

    normalised = section.replace("\u2212", "-")
    for metric in metrics:
        assert metric in normalised, f"{hid} spec metric {metric!r} missing from section"


def test_no_stale_preregistration_status_with_execution_record():
    """A stale pre-registration-only status must never coexist with an execution record."""
    for hid, sections in _h_id_sections().items():
        for section in sections:
            if "**Status:**" not in section[:3000]:
                continue
            status = _status_paragraph(section)
            if STALE_PREREGISTRATION not in status:
                continue
            has_execution = (
                ".experiments/nf_runs/" in section
                or re.search(r"\*\*(?:Result|Verdict)[^*]*\*\*[^\n]*REJECT", section)
            )
            assert not has_execution, (
                f"{hid} keeps stale pre-registration status despite an execution record: "
                f"{status[:200]}"
            )


def test_no_dangling_execution_forward_reference():
    """'recorded post-run below' must be followed by an execution record."""
    for hid, sections in _h_id_sections().items():
        for section in sections:
            if DANGLING_FORWARD_REF not in section.lower():
                continue
            has_inline = re.search(r"\*\*Execution \(REAL", section) is not None
            has_separate = any(
                re.search(r"(?m)^#{1,3} " + re.escape(hid) + r" execution result", s) is not None
                for s in sections
            )
            assert has_inline or has_separate, (
                f"{hid} promises an execution record below but contains none"
            )


def test_no_bare_preregistration_heading_when_execution_follows():
    """A bare 'PRE-REGISTERED' entry heading is stale when a later section executes."""
    for hid, sections in _h_id_sections().items():
        first = sections[0].split("\n", 1)[0]
        if not first.rstrip().endswith("PRE-REGISTERED"):
            continue
        later = "\n".join(sections[1:])
        assert not (".experiments/nf_runs/" in later and "REJECT" in later), (
            f"{hid} first heading is a bare PRE-REGISTERED while a later section "
            f"records an execution/artifact"
        )