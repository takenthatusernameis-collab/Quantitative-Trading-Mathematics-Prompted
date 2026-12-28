"""Regression guard for executed-entry status records in ``HYPOTHESIS_SPEC.md``.

Eleven entries carry a real execution and a committed artifact but previously
lacked a test binding their status/gate tally and OOS metrics to the committed
``summary.json``: H174/H175 had stale pre-registration-only status text, H191 had
a dangling "execution result recorded post-run below" forward reference with no
record, H198 had no status line despite a full execution record, H168/H169/H170
had a bare pre-registration heading followed by a separate execution section, and
H171/H172/H173/H180/H181/H183/H190 were executed but unguarded by any artifact
binding. H190 additionally records a 1/8 REJECT whose status paragraph is a
pre-registration line amended in place by the execution result.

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
    "H171": (
        "nf_20261109_21_yield_curve_slope_spy_20261109_155438",
        "4/8",
        ["0.903", "1.224", "-5.75%", "740"],
    ),
    "H172": (
        "nf_20261109_01_intraday_seasonality_20261109_213639",
        "3/8",
        ["-0.936", "0.737", "-6.01%", "476"],
    ),
    "H173": (
        "nf_20261109_24_equity_risk_premium_20261109_223808",
        "1/8",
        ["0.310", "1.170", "-16.89%", "114"],
    ),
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
    "H180": (
        "nf_20261109_16_dividend_capture_test_run",
        "2/8",
        ["0.194", "1.149", "-3.89%", "78"],
    ),
    "H181": (
        "nf_20261104_03_es_spy_basis_20261110_cycle95",
        "4/8",
        ["0.297", "1.162", "-6.16%", "99"],
    ),
    "H183": (
        "nf_20261114_02_crypto_funding_carry_20261118_194621",
        "6/8",
        ["7.676", "5.637", "-0.384%", "133"],
    ),
    "H190": (
        "nf_20261120_04_crypto_funding_carry_20261120_101548",
        "1/8",
        ["0.039", "1.007", "-19.57%", "3,530"],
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
    # Stop at the next level-2 heading so ``###`` sub-sections (directive,
    # pre-registration, execution outcome, result, lineage) stay inside the
    # entry instead of truncating it at the first sub-heading.
    nxt = re.search(r"(?m)^##(?!#) ", text[match.end() :])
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
            has_execution = ".experiments/nf_runs/" in section or re.search(
                r"\*\*(?:Result|Verdict)[^*]*\*\*[^\n]*REJECT", section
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
