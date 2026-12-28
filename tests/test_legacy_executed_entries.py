"""Regression guard for legacy executed entries without a dedicated artifact binding.

H96/H97/H102 and H149-H167 are REAL executions with committed
``.experiments/nf_runs/<id>/summary.json`` artifacts, but no existing test binds
their spec status/tally/OOS metrics to the committed artifact (the newer guards
cover H168-H201 and the H192-H196/H189 holes).  These entries were executed in
Cycles 10-81 and their spec sections carry the real result paragraphs.

The tests fail closed if:
* a spec entry is removed, its committed artifact citation disappears, or the
  artifact is missing;
* the recorded verdict is no longer REJECT;
* the spec's gate tally drifts from ``summary.json`` (or the summary loses its
  tally);
* any spec-rounded OOS Sharpe / profit factor / max-drawdown / trade count drifts
  from the committed artifact.

Rounding matches the spec tokens: 3 decimal places for Sharpe and profit factor,
2 decimal places for max drawdown as a percentage, and the raw integer trade
count.  H96/H97/H102 use the older summary schemas (``gate_eval_oos_val_test``
and ``gate_eval.oos_metrics``) and are handled by the schema-aware helpers.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
ARTIFACTS = ROOT / ".experiments" / "nf_runs"

# hid -> committed artifact directory containing summary.json.
ENTRIES = {
    "H96": "nf_20261105_15_corr_regime",
    "H97": "nf_20261105_18_concentration_rv",
    "H98": "nf_20261105_19_pead",
    "H102": "nf_20261106_05_btc_bond",
    "H149": "nf_20261108_14_gdx_gld_rv_spy",
    "H150": "nf_20261108_15_es_mm_flow_spy",
    "H151": "nf_20261108_18_tlt_rv_stress_spy",
    "H152": "nf_20261108_19_slv_gld_relmom_spy",
    "H153": "nf_20261108_25_tlt_spy_flight_quality_spy",
    "H154": "nf_20261108_17_short_rate_level",
    "H155": "nf_20261108_24_tnx_10y_level_spy",
    "H156": "nf_20261108_28_uup_rv_stress_spy",
    "H157": "nf_20261108_27_ewj_spy_relmom",
    "H158": "nf_20261108_30_vix_rv_vrp_spy",
    "H159": "nf_20261108_32_vvix_vix_spread_spy",
    "H160": "nf_20261109_01_ivol_dispersion_spy",
    "H161": "nf_20261109_02_g10_carry",
    "H162": "nf_20261108_29_cross_asset_return_dispersion",
    "H163": "nf_20261109_05_hyg_momentum_spy",
    "H164": "nf_20261108_26_gld_rv_stress_spy",
    "H165": "nf_20261109_08_spy_vix_corr_regime",
    "H166": "nf_20261109_09_kre_xlf_stress_spy",
    "H167": "nf_20261109_10_equity_vrp_timing",
}

EXPECTED_ENTRIES = {"H96", "H97", "H98", "H102", "H149", "H150"} | {
    f"H{index}" for index in range(151, 168)
}


def _section(hid: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(rf"(?m)^## {re.escape(hid)}\b", text)
    assert match is not None, f"{hid} section not found in HYPOTHESIS_SPEC.md"
    # An H-ID may span multiple consecutive level-2 headings (e.g. "## H98
    # Execution (...)"); absorb them so the binding covers the execution block.
    pos = match.end()
    while True:
        nxt = re.search(r"(?m)^##(?!#) ", text[pos:])
        if nxt is None:
            end = len(text)
            break
        candidate_start = pos + nxt.start()
        if not re.match(rf"## {re.escape(hid)}\b", text[candidate_start:]):
            end = candidate_start
            break
        pos = candidate_start + len(hid) + 2
    return text[match.start() : end]


def _load(artifact: str) -> dict:
    path = ARTIFACTS / artifact / "summary.json"
    assert path.exists(), f"committed artifact missing: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _oos_metrics(summary: dict) -> dict:
    """Return the pooled OOS Val+Test metrics for either summary schema."""
    if "oos_val_test" in summary:
        return summary["oos_val_test"]
    if "oos" in summary:
        return summary["oos"]
    if "gate_eval" in summary:
        return summary["gate_eval"]["oos_metrics"]
    if "gate_eval_oos_val_test" in summary:
        return summary["gate_eval_oos_val_test"]["oos_metrics"]
    raise AssertionError("summary has no recognizable OOS metrics block")


def _tally(summary: dict) -> tuple[int, int] | tuple[None, None]:
    """Return (passed, total) from whichever field the summary schema uses."""
    for key in ("gates_passed", "gates"):
        value = summary.get(key)
        if isinstance(value, str) and "/" in value:
            passed, total = value.split("/", 1)
            return int(passed), int(total)
    passed, total = summary.get("gates_passed"), summary.get("gates_total")
    if isinstance(passed, int) and isinstance(total, int):
        return passed, total
    if isinstance(summary.get("gate_pass_count"), int):
        return summary["gate_pass_count"], 9
    for blob in (summary.get("gate_eval"), summary.get("gate_eval_oos_val_test")):
        passes = blob.get("passes") if isinstance(blob, dict) else None
        if isinstance(passes, dict) and passes:
            return sum(passes.values()), len(passes)
    return None, None


def _rounded_metrics(metrics: dict) -> tuple[str, ...]:
    return (
        f"{metrics['sharpe']:.3f}",
        f"{metrics['profit_factor']:.3f}",
        f"{metrics['max_drawdown'] * 100:.2f}".replace("\u2212", "-"),
        str(int(metrics["trades"])),
    )


def test_expected_legacy_entries_are_covered() -> None:
    """The guard must not silently drop a previously unguarded executed entry."""
    assert set(ENTRIES) == EXPECTED_ENTRIES


@pytest.mark.parametrize("hid", sorted(ENTRIES))
def test_legacy_executed_entry_matches_committed_artifact(hid: str) -> None:
    artifact = ENTRIES[hid]
    section = _section(hid)
    normalized = section.replace("\u2212", "-")

    assert f".experiments/nf_runs/{artifact}/summary.json" in section, (
        f"{hid} does not cite its committed artifact"
    )
    assert "REJECT" in normalized, f"{hid} no longer records the real REJECT verdict"

    summary = _load(artifact)
    assert summary["verdict"] == "REJECT"

    passed, total = _tally(summary)
    assert passed is not None and total is not None, f"{hid} summary has no gate tally"
    assert f"{passed}/{total}" in normalized, (
        f"{hid} spec tally {passed}/{total} is missing from the spec"
    )

    for metric in _rounded_metrics(_oos_metrics(summary)):
        assert metric in normalized, f"{hid} spec metric {metric!r} is missing from the spec"


def test_h98_ablations_match_committed_artifact() -> None:
    """Bind H98's ablation paragraph to the committed artifact.

    The H98 execution block drifted after its OOS block was corrected: the
    ablation sentence still carried numbers from an earlier run.  The values are
    derived from ``summary.json`` so a stale ablation (or a re-run) fails closed.
    The equal-weight buy-hold benchmark is bound for Sharpe/DD/PF; its trade
    count is not asserted because a buy-hold benchmark has no trades by
    construction.
    """
    summary = _load("nf_20261105_19_pead")
    ablations = summary["gate_eval_oos_val_test"]["ablations"]
    section = _section("H98").replace("\u2212", "-")

    random_matched = ablations["random_exposure_matched"]
    assert (
        f"{random_matched['sharpe']:.3f}/PF {random_matched['profit_factor']:.3f}"
        f" ({int(random_matched['trades'])} trades, DD {random_matched['max_drawdown'] * 100:.2f}%"
    ) in section, "H98 random-exposure-matched ablation is stale"

    equal_weight = ablations["equal_weight_buy_hold_universe"]
    assert (
        f"Sharpe {equal_weight['sharpe']:.3f}/DD {equal_weight['max_drawdown'] * 100:.2f}%"
        f"/PF {equal_weight['profit_factor']:.3f}"
    ) in section, "H98 buy-hold ablation is stale"

    inverse = ablations["inverse_surprise_sign"]
    assert (
        f"Sharpe {inverse['sharpe']:.3f}/PF {inverse['profit_factor']:.3f}"
        f" ({int(inverse['trades'])} trades, DD {inverse['max_drawdown'] * 100:.2f}%"
    ) in section, "H98 inverse-signal ablation is stale"


def _ablations(summary: dict) -> dict:
    """Return the ablation block from any of the summary schemas in use."""
    blobs = (
        summary,
        summary.get("gate_eval_oos_val_test"),
        summary.get("gate_eval"),
    )
    for blob in blobs:
        if isinstance(blob, dict) and isinstance(blob.get("ablations"), dict):
            return blob["ablations"]
    return {}


def _ablation_fields(ablations: dict) -> dict[str, dict[str, str]]:
    """Map each non-benchmark ablation to its rounded spec tokens by field."""
    fields: dict[str, dict[str, str]] = {}
    for name, values in ablations.items():
        if not isinstance(values, dict) or name == "buy_hold_spy":
            continue
        entry: dict[str, str] = {}
        if "sharpe" in values:
            entry["sharpe"] = f"{values['sharpe']:.3f}"
        if "profit_factor" in values:
            entry["profit_factor"] = f"{values['profit_factor']:.3f}"
        if "max_drawdown" in values:
            entry["max_drawdown"] = f"{values['max_drawdown'] * 100:.2f}".replace("\u2212", "-")
        if "trades" in values:
            entry["trades"] = str(int(values["trades"]))
        if entry:
            fields[name] = entry
    return fields


def _ablation_text(section: str) -> str:
    lines = [line for line in section.splitlines() if "Ablation" in line]
    return "\n".join(lines).replace("\u2212", "-")


@pytest.mark.parametrize("hid", sorted(set(ENTRIES) - {"H98"}))
def test_legacy_executed_entry_ablations_match_committed_artifact(hid: str) -> None:
    """Bind the ablation paragraph of every legacy entry with an ablation block.

    H98 has a dedicated test because its ablation layout omits PF/trades for
    the equal-weight buy-hold benchmark.  For the others, every non-benchmark
    ablation's Sharpe/PF/max-drawdown/trade count must appear on an ablation
    line.  H102 stores its ablations under ``gate_eval["ablations"]``; the
    helper below covers all three summary schemas.
    """
    summary = _load(ENTRIES[hid])
    ablations = _ablations(summary)
    if not ablations:
        # Every entry in this guard has an ablation block in its committed
        # artifact (H102 nests it under ``gate_eval``).  A silent skip would
        # hide a schema/helper regression, so fail closed instead.
        pytest.fail(f"{hid} summary has no readable ablation block")

    expected = _ablation_fields(ablations)
    if not expected:
        pytest.fail(f"{hid} has no non-benchmark ablations to bind")

    text = _ablation_text(_section(hid))

    for name, fields in expected.items():
        for field in ("sharpe", "profit_factor", "max_drawdown", "trades"):
            if field in fields:
                assert fields[field] in text, (
                    f"{hid} ablation {name} {field}={fields[field]} is missing from the "
                    "spec ablation paragraph (stale or re-run)"
                )


# Entries whose spec states an explicit ``Buy-hold SPY`` benchmark ablation row.
# H98 uses a dedicated test (its key is ``equal_weight_buy_hold_universe``).
# H96/H97/H102 also state an explicit buy-hold row, so they are bound here too;
# their ``buy_hold_spy.trades`` is 0 (a benchmark has no round-trip trades) and
# is deliberately not bound, matching the helper below.
BUY_HOLD_ENTRIES = frozenset(f"H{index}" for index in range(149, 168)) | {
    "H96",
    "H97",
    "H102",
}


def _buy_hold_tokens(ablations: dict) -> dict[str, str]:
    """Rounded Sharpe/PF/max-drawdown tokens for the buy-hold benchmark row.

    The trade count is deliberately not bound: a buy-hold benchmark has no
    round-trip trades, and the stored count is a schema artifact that differs
    across experiments (0 for H96/H97/H102, 1 for H149-H167).
    """
    values = ablations.get("buy_hold_spy")
    if not isinstance(values, dict):
        return {}
    tokens: dict[str, str] = {}
    if "sharpe" in values:
        tokens["sharpe"] = f"{values['sharpe']:.3f}"
    if "profit_factor" in values:
        tokens["profit_factor"] = f"{values['profit_factor']:.3f}"
    if "max_drawdown" in values:
        tokens["max_drawdown"] = f"{values['max_drawdown'] * 100:.2f}".replace("\u2212", "-")
    return tokens


@pytest.mark.parametrize("hid", sorted(BUY_HOLD_ENTRIES))
def test_legacy_executed_entry_buy_hold_ablation_matches_committed_artifact(
    hid: str,
) -> None:
    """Bind the buy-hold benchmark ablation row of H96/H97/H102 and H149-H167 to the artifact.

    These are the legacy entries whose spec states an explicit ``Buy-hold SPY
    OOS`` row.  The row is checked against the committed summary so a stale or
    copy-pasted benchmark figure fails closed.  H166/H167 previously carried
    H149/H151's ``-33.72%`` buy-hold drawdown while their artifacts record
    ``-17.97%``; the spec was corrected to the artifact and this test now pins
    it.  The trade count is not bound because a buy-hold benchmark has no
    round-trip trades and the stored count is a schema artifact that differs
    across experiments (0 for H96/H97/H102, 1 for H149-H167).
    """
    summary = _load(ENTRIES[hid])
    ablations = _ablations(summary)
    assert "buy_hold_spy" in ablations, f"{hid} summary is missing buy_hold_spy"

    tokens = _buy_hold_tokens(ablations)
    assert tokens, f"{hid} buy_hold_spy has no Sharpe/PF/max-drawdown values"

    text = _section(hid).replace("\u2212", "-")
    for field, token in tokens.items():
        assert token in text, (
            f"{hid} buy-hold ablation {field}={token} is missing from the spec "
            "(stale or copy-pasted benchmark row)"
        )


@pytest.mark.parametrize(
    "hid, ablation_key, fields",
    [
        ("H150", "inverse_regime", ("trades",)),
        ("H162", "inverse_regime", ("sharpe",)),
        ("H165", "inverse_regime", ("profit_factor",)),
        ("H163", "random_exposure_matched", ("sharpe", "profit_factor", "max_drawdown", "trades")),
        ("H163", "inverse_regime", ("sharpe", "profit_factor", "max_drawdown", "trades")),
    ],
)
def test_corrected_legacy_ablation_values_derive_from_artifact(
    hid: str, ablation_key: str, fields: tuple[str, ...]
) -> None:
    """Pin the legacy ablation values corrected to the committed artifact."""
    summary = _load(ENTRIES[hid])
    ablations = _ablations(summary)
    assert ablation_key in ablations, f"{hid} summary is missing {ablation_key}"
    text = _ablation_text(_section(hid))
    for field in fields:
        token = _ablation_fields({ablation_key: ablations[ablation_key]})[ablation_key][field]
        assert token in text, (
            f"{hid} ablation {ablation_key} {field}={token} is missing from the spec "
            "ablation paragraph (stale or re-run)"
        )
