"""Regression guard for the five Cycle 1175 spec entries (H189/H192/H193/H195/H196).

H189 is the confirmed data-blocked case: it records no gate tally, no OOS
metrics and no committed artifact.  The four executed entries must carry a
``REJECT (X/8)`` tally and OOS metrics that bind to the committed
``summary.json``.  The guard fails closed when an artifact disappears, a tally
drifts, or the spec's rounded OOS numbers stop matching the artifact; the
tolerance is never wider than one half-ulp of the spec's own precision.
"""

from __future__ import annotations

import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
ARTIFACTS = ROOT / ".experiments" / "nf_runs"

EXECUTED = {
    "H192": "nf_20261121_02_innovation_intensity_20261121_174135",
    "H193": "nf_20261121_03_bab_beta_20261121_184109",
    "H195": "nf_20261121_05_price_delay_20261121_214249",
    "H196": "nf_20261122_01_share_turnover_20261122_003934",
}
DATA_BLOCKED = "H189"
ALL_HIDS = (*EXECUTED, DATA_BLOCKED)


def _section(hid: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(rf"(?m)^#{{1,3}} {re.escape(hid)}(?: |$)", text)
    assert match is not None, f"{hid} section not found"
    nxt = re.search(r"(?m)^##(?!#) ", text[match.end() :])
    end = match.end() + nxt.start() if nxt else len(text)
    return text[match.start() : end]


def _num(token: str) -> float:
    return float(token.replace("\u2212", "-").replace(",", ""))


def _half_ulp(token: str) -> float:
    cleaned = token.replace("\u2212", "-").replace(",", "")
    exponent = Decimal(cleaned).as_tuple().exponent
    return float(Decimal(1).scaleb(exponent) / 2)


def _oos_block(section_text: str) -> str:
    match = re.search(
        r"OOS Val\+Test\.(.*?)(?=Val Sharpe|Test Sharpe|Full sample|\*\*Gates|Benchmark / ablations)",
        section_text,
        re.DOTALL,
    )
    assert match is not None, "no OOS Val+Test block found"
    return re.sub(r"\*\*", "", match.group(1))


def _spec_metrics(section_text: str) -> dict[str, tuple[float, str]]:
    block = _oos_block(section_text)
    out: dict[str, tuple[float, str]] = {}
    patterns = {
        "sharpe": r"Sharpe\s*([+\u2212-]?[\d.]+)",
        "pf": r"PF\s*([+\u2212-]?[\d.]+)",
        "maxdd": r"maxDD\s*([+\u2212-]?[\d.]+)%",
        "trades": r"trades\s*([\d,]*\d)",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, block)
        assert match is not None, f"missing {key} in the OOS block"
        token = match.group(1)
        out[key] = (_num(token), token)
    return out


def _artifact(hid: str) -> dict:
    run = EXECUTED[hid]
    path = ARTIFACTS / run / "summary.json"
    assert path.exists(), f"committed artifact missing: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _summary_metrics(summary: dict) -> dict[str, float]:
    oos = summary["oos_val_test"]
    return {
        "sharpe": float(oos["sharpe"]),
        "pf": float(oos["profit_factor"]),
        # summary stores a fraction; the spec records maxDD in percent
        "maxdd": float(oos["max_drawdown"]) * 100.0,
        "trades": float(oos["trades"]),
    }


def test_all_five_headings_exist():
    for hid in ALL_HIDS:
        assert _section(hid), f"missing heading for {hid}"


def test_h189_is_documented_as_data_blocked():
    section = _section(DATA_BLOCKED)
    assert "data-blocked" in section.lower()
    assert "28/100" in section and "29/100" in section
    assert "40-name minimum" in section
    assert not re.search(r"REJECT \(\d+/\d+\)", section), "H189 must not record a gate tally"
    assert not re.search(r"\.experiments/nf_runs/", section), "H189 must not cite an artifact"


@pytest.mark.parametrize("hid", tuple(EXECUTED))
def test_executed_entry_binds_to_committed_artifact(hid: str):
    section = _section(hid)
    summary = _artifact(hid)

    assert EXECUTED[hid] in section, f"{hid}: spec does not cite its committed run"
    assert summary["verdict"] == "REJECT"

    header = re.search(r"\*\*Status:\*\*.*?REJECT \((\d+)/(\d+)\)", section, re.DOTALL)
    assert header is not None, f"{hid}: no REJECT (X/8) tally"
    assert int(header.group(1)) == summary["gates_passed"]
    assert int(header.group(2)) == summary["gates_total"]

    spec_metrics = _spec_metrics(section)
    summary_metrics = _summary_metrics(summary)
    assert set(spec_metrics) == set(summary_metrics)
    for key, (spec_value, token) in spec_metrics.items():
        tolerance = _half_ulp(token)
        assert abs(spec_value - summary_metrics[key]) <= tolerance, (
            f"{hid}: {key} spec={spec_value} artifact={summary_metrics[key]} tolerance={tolerance}"
        )
