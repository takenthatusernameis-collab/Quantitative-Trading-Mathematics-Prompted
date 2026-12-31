"""Schema guard for experiment artifacts under ``.experiments/nf_runs/``.

Forward-looking guard implementing the immediate recommendation in
``EXPERIMENT_ARTIFACT_AUDIT.md`` ("Add a schema validation test to CI to
prevent future inconsistency"):

* every committed ``summary.json`` must be parseable JSON decoding to an
  object (catches corruption / truncated writes);
* the ``verdict`` key is the corpus's dominant shared key and must remain
  near-universal (>= 90%), so new runners that omit it are caught.

Historical pre-contract artifacts are documented rather than failed so the
guard does not regress the suite: 8 directories have no ``summary.json`` at
all (incomplete runs), and a handful of summaries lack a canonical
``verdict`` value (see ``EXPERIMENT_ARTIFACT_AUDIT.md``). These are locked
in by ``test_incomplete_runs_match_audit_inventory``.

Read-only: does not modify ``src/qtr``, frozen-contract tests, or artifacts.
"""

import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NF_RUNS = ROOT / ".experiments" / "nf_runs"


def _summary_paths():
    return sorted(p for p in NF_RUNS.glob("*/summary.json") if p.is_file())


SUMMARY_PATHS = _summary_paths()

# Inventory of directories with no summary.json, per
# EXPERIMENT_ARTIFACT_AUDIT.md (incomplete / early-terminated runs).
EXPECTED_INCOMPLETE = frozenset(
    {
        "nf_20261109_15_tax_loss_harvesting_20261110_025201",
        "nf_20261109_24_equity_risk_premium_20261109_223319",
        "nf_20261109_24_equity_risk_premium_20261109_223333",
        "nf_20261109_24_equity_risk_premium_20261109_223703",
        "nf_20261109_24_equity_risk_premium_20261109_223731",
        "nf_20261109_26_etf_nav_arbitrage_20261109_234200",
        "nf_20261110_01_treasury_auction_20261110_045905",
        "nf_20261110_01_treasury_auction_20261110_045929",
        # Cycle 256 probe artifacts (coverage.json only): free-data availability
        # probes, not backtest experiments, so they have no summary.json by design.
        # First run (Cycle 256, 07:36:18) and second run (Cycle 256, 14:29:22)
        # both lack summary.json and remain incomplete by design.
        # Third run (Cycle 265, 18:01:03) likewise.
        "nf_20261122_03_sp500_membership_priceleg_20261122_073618",
        "nf_20261122_03_sp500_membership_priceleg_20261122_142922",
        "nf_20261122_03_sp500_membership_priceleg_20261122_180103",
        # Cycle 308 probe artifact (coverage.json only): first real execution of
        # scripts/probe_sec_13f_holdings.py against SEC EDGAR (Berkshire +
        # MassMutual), a free-data availability probe, not a backtest, so it has
        # no summary.json by design.
        "nf_20261125_01_sec13f_availability_20261125_055740",
    }
)


@pytest.mark.parametrize("path", SUMMARY_PATHS, ids=[p.parent.name for p in SUMMARY_PATHS])
def test_summary_json_is_valid_json_object(path):
    """Every summary.json must be parseable JSON and decode to an object."""
    with open(path) as f:
        data = json.load(f)
    assert isinstance(data, dict), f"{path.parent.name}: summary.json is not a JSON object"


def test_verdict_key_is_near_universal():
    """``verdict`` is the corpus's dominant shared key.

    Requires >= 90% coverage: new runners that omit ``verdict`` are caught
    without failing on the pre-contract historical summaries that lack it.
    """
    total = len(SUMMARY_PATHS)
    assert total > 0, "no summary.json files found under .experiments/nf_runs"
    with_verdict = 0
    for path in SUMMARY_PATHS:
        with open(path) as f:
            data = json.load(f)
        if "verdict" in data:
            with_verdict += 1
    assert with_verdict / total >= 0.90, (
        f"verdict key in {with_verdict}/{total} ({100 * with_verdict / total:.1f}%) < 90%"
    )


def test_incomplete_runs_match_audit_inventory():
    """The set of directories without summary.json matches the audit inventory.

    Locks in the EXPERIMENT_ARTIFACT_AUDIT.md finding so any new incomplete
    run (or recovery of one of these) is surfaced as a deliberate test
    change rather than a silent regression.
    """
    actual = frozenset(
        d.name for d in NF_RUNS.iterdir() if d.is_dir() and not (d / "summary.json").is_file()
    )
    assert actual == EXPECTED_INCOMPLETE, (
        f"incomplete-run set changed: {sorted(actual)} vs expected {sorted(EXPECTED_INCOMPLETE)}"
    )


# Summary statistics pinned from EXPERIMENT_ARTIFACT_AUDIT.md (re-verified
# 2026-11-18 by recomputing from the corpus). The audit doc previously stated
# 87 distinct keys / 6 keys >=50% / 1 key >=80% / 19 cache-only directories;
# the corpus actually has 131 / 9 / 3 / 11 as of Cycle 115. These pins make
# the summary recomputable so a future audit cannot silently drift from the
# artifacts. The Cycle 115 H182 run (5 new summaries) added
# `information_ratio_vs_equal_weight` (1 distinct key) and pushed
# `oos_val_test` over the 50% threshold while `selected_params` fell below it.
# Cycle 213 added one summary (+1 directory): the full-window H183 crypto
# funding-carry re-run `nf_20261114_02_crypto_funding_carry_20261118_194621`
# (the earlier truncated `…_20261118_163437` artifact is preserved). Key
# statistics are unchanged: 134 distinct keys, the same >=50% / >=80% sets.
# Cycle 215 added one summary (+1 directory): the H184 commodity
# term-structure-carry run
# `nf_20261114_01_commodity_termstructure_carry_20261119_cycle215`. It adds
# five keys (+5 distinct): `benchmark_comparison`,
# `benchmark_passive_front_month_long_oos`, `benchmark_pvalue_two_sided`,
# `full_sample` and `information_ratio_vs_passive_front_month`. Each appears
# in one of 104 summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 219 added one summary (+1 directory): the H186 commodity commercial
# hedging-pressure run
# `nf_20261119_02_commodity_hedging_pressure_20261119_093333`. It adds three
# top-level keys (distinct keys 143 -> 146):
# `benchmark_passive_equal_weight_long_oos`,
# `information_ratio_vs_passive_book` and
# `train_input_collinearity_hp_vs_change`. Each appears in one of 105
# summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 230 added one summary (+1 directory): the H187 equity accounting
# accruals run
# `nf_20261120_01_equity_accruals_20261120_062010`. It adds one top-level
# key (distinct keys 146 -> 147): `train_input_collinearity_accruals_vs_asset_growth`
# (the other keys `benchmark_passive_equal_weight_long_oos` and
# `information_ratio_vs_passive_book` were already introduced by H186).
# Each appears in one of 106 summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 232 added one summary (+1 directory): the H188 equity net share
# issuance run
# `nf_20261120_02_net_share_issuance_20261120_075812`. It adds two top-level
# keys (distinct keys 147 -> 149): `train_input_collinearity_net_issuance_vs_buyback`
# and `train_input_collinearity_vs_h187`. Each appears in one of 107 summaries,
# so the >=50% / >=80% sets are unchanged.
# Cycle 235 added one summary (+1 directory): the H190 crypto perpetual funding/basis
# cross-section run `nf_20261120_04_crypto_funding_carry_20261120_101548`. It adds one
# top-level key (distinct keys 149 -> 150): `train_input_collinearity`, a nested dict
# holding the three pairwise feature-collinearity diagnostics
# `funding_annualized_vs_basis_annualized`,
# `funding_annualized_vs_carry_combined` and
# `basis_annualized_vs_carry_combined` (nested, so they do not add to the top-level
# distinct-key count). Each appears in one of 108 summaries, so the >=50% / >=80% sets
# are unchanged. (H-ID note: this runner is H190, not H189 — H189 is reserved by the
# data-blocked gross-profitability candidate NF-20261120-03.)
# Cycle 245 added one summary (+1 directory): the H191 equity value /
# book-to-price & cash-flow-yield cross-section run
# `nf_20261121_01_equity_value_20261121_144056`. It adds one top-level key
# (distinct keys 150 -> 151): `train_input_collinearity_bp_vs_cfy`, the
# book-to-price vs cash-flow-yield Spearman diagnostic (the sibling H187/H188
# runners use distinct collinearity-key names, so each adds its own key). The key
# appears in one of 109 summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 246 added one summary (+1 directory): the H192 innovation-intensity
# (R&D / revenue, R&D / assets) cross-section run
# `nf_20261121_02_innovation_intensity_20261121_174135`. It adds one top-level
# key (distinct keys 151 -> 152): `train_input_collinearity_rd_intensity_vs_rd_to_assets`,
# the R&D/revenue vs R&D/assets Spearman diagnostic (a sibling-collinearity key
# name distinct from H187/H188/H190/H191, so it adds its own key). The key
# appears in one of 110 summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 247 added one summary (+1 directory): the H193 betting-against-beta
# cross-section run `nf_20261121_03_bab_beta_20261121_184109`. It adds one
# top-level key (distinct keys 152 -> 153):
# `train_input_collinearity_beta126_vs_beta252`, the 6-month vs 12-month beta
# Spearman diagnostic (a sibling-collinearity key name distinct from
# H187/H188/H190/H191/H192, so it adds its own key). The key appears in one of
# 111 summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 248 added one summary (+1 directory): the H194 stock-level coskewness /
# systematic skewness cross-section run
# `nf_20261121_04_coskewness_20261121_194429`. It adds two top-level keys
# (distinct keys 153 -> 155): `train_input_collinearity_coskew126_vs_coskew252`,
# the 6-month vs 12-month coskewness Spearman diagnostic, and
# `train_mechanism_separation`, a nested dict holding the cross-sectional
# Spearman diagnostics vs beta_252 and beta_126 (H193) for mechanism separation.
# Each appears in one of 112 summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 249 added one summary (+1 directory): the H195 stock-level price-delay
# (Hou-Moskowitz 2005 market-frictions) cross-section run
# `nf_20261121_05_price_delay_20261121_214249`. It adds one top-level key
# (distinct keys 155 -> 156):
# `train_input_collinearity_delay126_vs_delay252`, the 6-month vs 12-month delay
# Spearman diagnostic (a sibling-collinearity key name distinct from
# H187/H188/H190/H191/H192/H193/H194, so it adds its own key). The key appears in
# one of 113 summaries, so the >=50% / >=80% sets are unchanged. (The runner's
# first execution was abandoned mid-run after a delay-panel bug left ~95% of the
# panel NaN -- that incomplete artifact was deleted, so the incomplete-run set is
# unchanged at 8; only the valid summary-bearing run is counted here.)
# Cycle 250 added one summary (+1 directory): the H196 stock-level share-turnover
# (liquidity / trading-activity) cross-section run
# `nf_20261122_01_share_turnover_20261122_003934`. It adds one top-level key
# (distinct keys 156 -> 157):
# `train_input_collinearity_turnover21_vs_turnover252`, the 1-month vs 1-year
# turnover Spearman diagnostic (a sibling-collinearity key name distinct from
# H187/H188/H190/H191/H192/H193/H194/H195, so it adds its own key). The key appears
# in one of 114 summaries, so the >=50% / >=80% sets are unchanged.
# Cycle 253 added one summary (+1 directory): the H197 capital-structure /
# financial-distress (equity-to-debt / Merton distance-to-default) cross-section
# run `nf_20261122_02_financial_distress_20261122_033354`. It adds one top-level
# key (distinct keys 157 -> 158):
# `train_input_collinearity_equity_to_debt_vs_distance_to_default`, the
# equity-to-debt vs distance-to-default Spearman diagnostic (a sibling-
# collinearity key name distinct from
# H187/H188/H190/H191/H192/H193/H194/H195/H196, so it adds its own key). The key
# appears in one of 115 summaries, so the >=50% / >=80% sets are unchanged.
#
# Cycle 256 (2026-11-22) added two top-level probe directories,
# `nf_20261122_03_sp500_membership_priceleg_20261122_073618` and
# `nf_20261122_03_sp500_membership_priceleg_20261122_142922`, each a *probe*
# artifact (coverage.json only, no summary.json) from
# `scripts/probe_sp500_membership_priceleg.py`. Cycle 265 added a third probe
# directory (`..._180103`) and one complete H198 experiment directory
# (`nf_20261122_03_sp500_membership_event_drift_20261122_181520`) carrying a
# summary.json. The two probes add directories only, while the H198 run adds one
# directory and one summary, so EXPECTED_TOTAL_DIRS increments (125 -> 127) and
# EXPECTED_SUMMARY_COUNT increments (115 -> 116); the key-frequency sets and the
# cache-only count are unchanged.
# Cycle 273 (2026-11-23) added one complete H199 experiment directory
# (`nf_20261122_04_size_premium_20261123_004459`) carrying a summary.json.
# The H199 market-cap size premium run adds one directory and one summary, so
# EXPECTED_TOTAL_DIRS increments (127 -> 128) and EXPECTED_SUMMARY_COUNT
# increments (116 -> 117). Its 26 summary keys are all already present in the
# corpus, so EXPECTED_DISTINCT_KEYS (158), the >=50% / >=80% key sets, and the
# cache-only count are unchanged.
# Cycle 308 (2026-11-25) added one top-level probe directory
# (`nf_20261125_01_sec13f_availability_20261125_055740`), a *probe* artifact
# (coverage.json only, no summary.json) from the first real execution of
# `scripts/probe_sec_13f_holdings.py` against SEC EDGAR. It adds a directory
# only, so EXPECTED_TOTAL_DIRS increments (128 -> 129); EXPECTED_SUMMARY_COUNT,
# the key-frequency sets, and the cache-only count are unchanged.
# Cycle 308 (2026-11-25) also added one complete H200 experiment directory
# (`nf_20261125_01_institutional_flow_20261125_071915`) carrying a summary.json,
# and Cycle 310 (2026-11-25) added one complete H201 experiment directory
# (`nf_20261125_02_short_interest_20261125_091617`) carrying a summary.json.
# The two complete runs add two directories and two summaries, so
# EXPECTED_TOTAL_DIRS increments (129 -> 131) and EXPECTED_SUMMARY_COUNT
# increments (117 -> 119); the cache-only count is unchanged (11). The
# H200/H201 summaries introduce one new distinct key over the corpus, so
# EXPECTED_DISTINCT_KEYS increments (158 -> 159); the >=50% / >=80% key sets
# are unchanged.
# Cycle 1127 (2026-12-26) added one complete H199 correction directory
# (`nf_20261122_04_size_premium_h199_correction_20261226`): the guarded
# full-history (52-frame) re-run that supersedes the coverage-invalid 12-frame
# artifact. It adds one directory and one summary, so
# EXPECTED_TOTAL_DIRS increments (131 -> 132) and EXPECTED_SUMMARY_COUNT
# increments (119 -> 120); the distinct-key count (159) is unchanged because
# the summary uses the same top-level schema. The new summary's `ablations`
# key moves into the >=80% set (it was below that threshold before); the
# >=50% set is unchanged.
# Cycle 321 (2026-12-27) added one complete H200 correction directory
# (`nf_20261125_01_institutional_flow_h200_correction_20261227`), guarded by
# `tests/test_h200_correction_record.py`: the coverage-enforced re-run that
# supersedes the coverage-invalid 2026-11-25 H200 artifact, whose train grid was all zeros
# artifact, whose train grid was all zeros (the selected parameter row was an
# arbitrary tie-break and the OOS number was not selection-validated). The
# guarded run enforces a valid train window (first signal <= train_end,
# >= 252 active train days, finite nonzero best train Sharpe) and writes
# data_meta.json. It adds one directory and one summary, so EXPECTED_TOTAL_DIRS
# increments (132 -> 133) and EXPECTED_SUMMARY_COUNT increments (120 -> 121);
# all summary keys are already present in the corpus, so EXPECTED_DISTINCT_KEYS
# (159) and the >=50% / >=80% key sets are unchanged. The new summary's
# `data` block gains coverage sub-keys (top-level key set unchanged).
# Cycle 1304 (2026-12-31) added one complete H189 broad gross-profitability directory
# (`nf_20261231_02_h189_broad_gross_profitability_20261231_133453`): the broad-universe
# (S&P 500/400/600) gross-profitability cross-section executed in Cycle 1304 and REJECTed
# 4/8 (OOS Sharpe +0.627, PF 1.112). It adds one directory and one summary, so
# EXPECTED_TOTAL_DIRS increments (133 -> 134) and EXPECTED_SUMMARY_COUNT increments
# (121 -> 122). Its summary introduces one previously-absent top-level key, pushing
# EXPECTED_DISTINCT_KEYS (159 -> 160); the >=50% / >=80% key *sets* are unchanged
# (>=80%: ablations, data, gates, verdict; >=50%: those plus hypothesis, nf_id,
# experiment, gates_passed, oos_val_test), and the verdict frequency moves 116 -> 117.
EXPECTED_TOTAL_DIRS = 134
EXPECTED_SUMMARY_COUNT = 122
EXPECTED_CACHE_ONLY_DIRS = 11
EXPECTED_DISTINCT_KEYS = 160
EXPECTED_KEYS_GE_50_PCT = frozenset(
    {
        "ablations",
        "data",
        "experiment",
        "gates",
        "gates_passed",
        "hypothesis",
        "nf_id",
        "oos_val_test",
        "verdict",
    }
)
EXPECTED_KEYS_GE_80_PCT = frozenset({"ablations", "data", "gates", "verdict"})


def _key_counts():
    """Return (per-key frequency, number of summaries) over the corpus."""
    counts: dict[str, int] = {}
    total = 0
    for path in SUMMARY_PATHS:
        total += 1
        with open(path) as f:
            data = json.load(f)
        for key in data:
            counts[key] = counts.get(key, 0) + 1
    return counts, total


def test_summary_statistics_match_audit_inventory():
    """Distinct-key and frequency statistics match the pinned audit summary."""
    counts, total = _key_counts()
    assert total == EXPECTED_SUMMARY_COUNT
    assert len(counts) == EXPECTED_DISTINCT_KEYS, (
        f"distinct keys changed: {len(counts)} vs expected {EXPECTED_DISTINCT_KEYS}"
    )
    ge_50 = frozenset(key for key, count in counts.items() if count >= 0.5 * total)
    ge_80 = frozenset(key for key, count in counts.items() if count >= 0.8 * total)
    assert ge_50 == EXPECTED_KEYS_GE_50_PCT, (
        f"keys >=50% changed: {sorted(ge_50)} vs expected {sorted(EXPECTED_KEYS_GE_50_PCT)}"
    )
    assert ge_80 == EXPECTED_KEYS_GE_80_PCT, (
        f"keys >=80% changed: {sorted(ge_80)} vs expected {sorted(EXPECTED_KEYS_GE_80_PCT)}"
    )


def test_cache_only_directory_inventory_matches_audit():
    """The number of cache-only subdirectories matches the audit inventory."""
    cache_dirs = [
        os.path.join(root, name)
        for root, dirnames, _ in os.walk(NF_RUNS)
        for name in dirnames
        if "cache" in name.lower()
    ]
    assert len(cache_dirs) == EXPECTED_CACHE_ONLY_DIRS, (
        f"cache-only directory count changed: {len(cache_dirs)} vs "
        f"expected {EXPECTED_CACHE_ONLY_DIRS}"
    )


def test_total_directory_inventory_matches_audit():
    """The number of top-level artifact directories matches the audit inventory."""
    total_dirs = sum(1 for d in NF_RUNS.iterdir() if d.is_dir())
    assert total_dirs == EXPECTED_TOTAL_DIRS, (
        f"total artifact directories changed: {total_dirs} vs expected {EXPECTED_TOTAL_DIRS}"
    )


def test_experiment_audit_doc_matches_corpus():
    """The EXPERIMENT_ARTIFACT_AUDIT.md headline inventory matches the corpus.

    Parses the Coverage Statistics rows, Top Keys rows, Identity field table,
    the header's Last-refreshed corpus counts and Scope directory count, and
    all per-key field tables (Timing, Selected Parameters, Selection
    Diagnostics, OOS Metrics, Benchmark Comparison, Worst-Regime,
    Walk-Forward Stability) of the audit doc and asserts they match the
    computed corpus, so the doc cannot silently drift from the artifacts.
    """
    import re

    AUDIT = ROOT / "EXPERIMENT_ARTIFACT_AUDIT.md"
    text = AUDIT.read_text()

    header = re.search(
        r"\*\*Last refreshed:\*\*[^\n]*?corpus (\d+) directories / (\d+) summaries / "
        r"(\d+) distinct keys",
        text,
    )
    assert header is not None, "Last refreshed corpus counts not found"
    assert tuple(map(int, header.groups())) == (
        EXPECTED_TOTAL_DIRS,
        EXPECTED_SUMMARY_COUNT,
        EXPECTED_DISTINCT_KEYS,
    ), (
        f"Last refreshed corpus counts {header.groups()} != expected "
        f"{(EXPECTED_TOTAL_DIRS, EXPECTED_SUMMARY_COUNT, EXPECTED_DISTINCT_KEYS)}"
    )

    scope = re.search(r"\*\*Scope:\*\* All (\d+) top-level directories", text)
    assert scope is not None, "Scope directory count not found"
    assert int(scope.group(1)) == EXPECTED_TOTAL_DIRS, (
        f"Scope directory count {scope.group(1)} != expected {EXPECTED_TOTAL_DIRS}"
    )

    def stat(label):
        m = re.search(rf"\| {re.escape(label)} \| (\d+)", text)
        assert m is not None, f"Coverage Statistics row not found: {label}"
        return int(m.group(1))

    assert stat("Total artifact directories") == EXPECTED_TOTAL_DIRS
    assert stat("Directories with `summary.json`") == EXPECTED_SUMMARY_COUNT
    assert stat("Directories without `summary.json` (incomplete, top-level)") == 12
    assert stat("Cache-only subdirectories") == EXPECTED_CACHE_ONLY_DIRS
    assert stat("Distinct keys across all summaries") == EXPECTED_DISTINCT_KEYS
    assert stat("Keys appearing in ≥50% of summaries") == len(EXPECTED_KEYS_GE_50_PCT)
    assert stat("Keys appearing in ≥80% of summaries") == len(EXPECTED_KEYS_GE_80_PCT)

    # Top Keys table: first column key, second column frequency, third percentage.
    top_section = text.split("## Top Keys by Frequency", 1)[1].split("##", 1)[0]
    rows = re.findall(r"\| `(\w+)` \| (\d+) \| ([\d.]+)%", top_section)
    assert len(rows) == 10, f"expected 10 top-key rows, got {len(rows)}"

    # Frequencies and percentages must match the computed corpus counts.
    counts, total = _key_counts()
    for key, freq, pct in rows:
        assert counts.get(key, 0) == int(freq), (
            f"top-key frequency mismatch for {key}: doc {freq} vs corpus {counts.get(key, 0)}"
        )
        expected_pct = round(int(freq) / total * 100, 1)
        assert float(pct) == expected_pct, (
            f"top-key percentage mismatch for {key}: doc {pct} vs computed {expected_pct}"
        )

    # >=80 parenthetical key names must match the computed corpus.
    ge80_row = re.search(r"\| Keys appearing in ≥80% of summaries \| \d+ \(([^)]*)\)", text)
    assert ge80_row is not None, ">=80% row parenthetical not found"
    doc_ge80 = [k.strip().strip("`") for k in ge80_row.group(1).split(",")]
    assert sorted(doc_ge80) == sorted(EXPECTED_KEYS_GE_80_PCT), (
        f">=80% key names mismatch: doc {doc_ge80} vs expected {sorted(EXPECTED_KEYS_GE_80_PCT)}"
    )

    # Every Identity row's presence count must match the computed corpus.
    identity_section = text.split("### Identity Fields", 1)[1].split("### Timing Fields", 1)[0]
    identity_rows = re.findall(
        r"^\| `([^`]+)` \| (\d+) \(\d+\.\d%\) \| \d+ \|", identity_section, re.M
    )
    assert len(identity_rows) == 11, f"expected 11 Identity rows, got {len(identity_rows)}"
    for field, present in identity_rows:
        assert counts.get(field, 0) == int(present), (
            f"Identity presence mismatch for {field}: doc {present} vs corpus {counts.get(field, 0)}"
        )

    # Every per-key field table (Timing, Selected Parameters, Selection
    # Diagnostics, OOS Metrics, Benchmark Comparison, Worst-Regime,
    # Walk-Forward Stability) must match the computed corpus, so no table in
    # the audit doc - not just the headline and top-10 - can silently drift.
    per_key_sections = re.findall(
        r"^### (.+?) \((\d+) distinct keys?[^\n]*\n((?:\|.*\n?)*)", text, re.M
    )
    assert len(per_key_sections) == 7, f"expected 7 per-key tables, got {len(per_key_sections)}"
    for name, declared, block in per_key_sections:
        table_rows = re.findall(r"^\| `([^`]+)` \| (\d+) \|", block, re.M)
        assert len(table_rows) == int(declared), (
            f"{name}: {len(table_rows)} rows vs declared {declared} distinct keys"
        )
        for key, n in table_rows:
            assert counts.get(key, 0) == int(n), (
                f"{name} count mismatch for {key}: doc {n} vs corpus {counts.get(key, 0)}"
            )
