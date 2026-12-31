# Experiment Artifact Schema Audit

**Date:** 2026-11-11
**Last refreshed:** 2026-12-31 (Cycle 1304 H189 broad execution; corpus 134 directories / 122 summaries / 160 distinct keys)
**Scope:** All 134 top-level directories under `.experiments/nf_runs/` (original audit: 116)
**Trigger:** Handoff directive to shift to auditing/infrastructure (free-data family discovery exhausted)

> **Re-verified 2026-11-13:** the summary statistics below were recomputed directly from the
> corpus (`os.walk` over every `summary.json`, 95 files) and corrected. The prior summary
> claimed 87 distinct keys, 6 keys ≥50%, 1 key ≥80%, and 19 cache-only directories; the
> actual values are **130 / 9 / 3 / 11**. The detailed per-key tables were already correct
> and are unchanged. These counts are now pinned by
> `tests/test_experiment_artifact_schema.py` so the summary cannot silently drift again.

> **Re-verified 2026-11-14 (Cycle 115):** the H182 insider-signal experiment ran and produced
> 5 new `summary.json` artifacts (`.experiments/nf_runs/nf_20261110_08_insider_signal_20261114_*`),
> moving the corpus to **108 directories / 100 summaries / 131 distinct keys / 9 keys ≥50%
> / 3 keys ≥80% / 11 cache-only directories**. The new runner introduced exactly one new
> key (`information_ratio_vs_equal_weight`) and pushed `oos_val_test` over the 50% threshold
> while `selected_params` (49→54/100, still below 50%) dropped out of the ≥50% set. The
> incomplete-run set (8) and cache-only directory set (11) are unchanged. The pins in
> `tests/test_experiment_artifact_schema.py` and the coverage table below were updated to the
> Cycle 115 values; the per-key frequency tables are unchanged except for the two moved keys.

> **Re-verified 2026-11-20 (Cycle 236):** subsequent H183–H190 runs added 8 more summary.json
> artifacts (Cycles 213, 215, 219, 230, 232, 235), moving the corpus to **116 directories /
> 108 summaries / 150 distinct keys / 9 keys ≥50% / 3 keys ≥80% / 11 cache-only directories**.
> The ≥50% and ≥80% key sets are unchanged. The pins in
> `tests/test_experiment_artifact_schema.py` were updated to the Cycle 236 values.

> **Re-verified 2026-12-27 (full re-audit):** the corpus is now **133 directories / 121 summaries /
> 159 distinct keys / 9 keys ≥50% / 4 keys ≥80% / 11 cache-only subdirectories / 12 top-level
> directories without `summary.json`**. The 12-entry incomplete set adds the three Cycle 256
> SP500-membership price-leg coverage-only probes (`nf_20261122_03_sp500_membership_priceleg_*`)
> and the Cycle 308 SEC 13F availability probe (`nf_20261125_01_sec13f_availability_*`), all
> `coverage.json`-only by design. The ≥80% set gained `ablations` (96/120 = 80.0%). All per-key
> tables below were regenerated from the corpus; the schema test pins the corpus counts
> (133/121/159) and the incomplete set, and these tables are kept in sync with it.

> **Re-verified 2026-12-31 (Cycle 1304, H189 broad gross profitability):** the broad
> S&P 500/400/600 gross-profitability cross-section
> (`nf_20261231_02_h189_broad_gross_profitability_20261231_133453`, REJECT 4/8) added one
> top-level directory and one `summary.json`, moving the corpus to **134 directories /
> 122 summaries / 160 distinct keys**; its summary introduced one previously-absent key,
> while the ≥50% / ≥80% key sets are unchanged (≥80%: `ablations`, `data`, `gates`,
> `verdict`; ≥50%: those plus `hypothesis`, `nf_id`, `experiment`, `gates_passed`,
> `oos_val_test`) and the `verdict` frequency moved 116 -> 117. The 2026-12-27 full
> re-audit (133/121/159) is retained above as historical; the coverage table, executive
> summary, per-key tables, header, and Scope now reflect the current corpus and are pinned
> by `tests/test_experiment_artifact_schema.py`.

---

## Executive Summary

Audit of 134 experiment artifact directories reveals **severe schema inconsistency** across `summary.json` files. 122 directories contain a `summary.json`; 12 top-level directories have only `grid.csv`/`auctions.csv`/`coverage.json` (incomplete runs), and 11 nested cache-only subdirectories exist.

**Key finding:** No two experiment summaries share an identical schema. There are 160 distinct keys across 122 files, with only 1 key (`verdict`) appearing in >90% of files. Critical fields like `hypothesis`, `nf_id`, `timestamp_utc`, `selected` parameters, and OOS metrics are missing from 30–80% of artifacts.

This inconsistency prevents programmatic analysis of the experiment corpus and undermines reproducibility guarantees.

---

## Coverage Statistics

| Metric | Count |
|--------|-------|
| Total artifact directories | 134 |
| Directories with `summary.json` | 122 |
| Directories without `summary.json` (incomplete, top-level) | 12 |
| Cache-only subdirectories | 11 |
| Distinct keys across all summaries | 160 |
| Keys appearing in ≥50% of summaries | 9 |
| Keys appearing in ≥80% of summaries | 4 (`ablations`, `data`, `gates`, `verdict`) |

---

## Top Keys by Frequency

| Key | Frequency | % of Summaries |
|-----|-----------|----------------|
| `verdict` | 117 | 95.9% |
| `data` | 115 | 94.3% |
| `gates` | 110 | 90.2% |
| `ablations` | 98 | 80.3% |
| `hypothesis` | 92 | 75.4% |
| `nf_id` | 90 | 73.8% |
| `experiment` | 82 | 67.2% |
| `gates_passed` | 79 | 64.8% |
| `oos_val_test` | 73 | 59.8% |
| `selected_params` | 49 | 40.2% |

---

## Critical Field Inconsistency

### Identity Fields
| Field | Present In | Missing From | Notes |
|-------|------------|--------------|-------|
| `hypothesis` | 92 (75.4%) | 30 | Sometimes `hypothesis_id`, `h_id`, `family_id` |
| `nf_id` | 90 (73.8%) | 32 | Sometimes `nf_id_exec`, `nf_id_prereg_lineage` |
| `experiment` | 82 (67.2%) | 40 | Often replaced by `name` or `experiment_name` |
| `experiment_id` | 21 (17.2%) | 99 | Numeric/alt identifier |
| `nf_id_exec` | 18 (14.8%) | 102 | Execution-scoped NF id |
| `hypothesis_id` | 10 (8.2%) | 110 | Alternative hypothesis label |
| `family_id` | 5 (4.1%) | 115 | Alternative family label |
| `name` | 5 (4.1%) | 115 | Short experiment name |
| `experiment_name` | 2 (1.6%) | 118 | Human-readable name |
| `family` | 2 (1.6%) | 118 | Direct family label |
| `nf_id_prereg_lineage` | 1 (0.8%) | 119 | Preregistration lineage id |

### Timing Fields (9 distinct keys for the same concept)
| Key | Count | Example Value |
|-----|-------|---------------|
| `runtime_sec` | 50 | `10.319` |
| `timestamp_utc` | 46 | `"2026-11-10T13:09:48Z"` |
| `elapsed_s` | 20 | `10.319` |
| `timestamp` | 9 | `"2026-11-10T13:09:48Z"` |
| `runtime_s` | 8 | `10.319` |
| `duration_seconds` | 5 | `10.319` |
| `elapsed_seconds` | 5 | `10.319` |
| `runtime_seconds` | 2 | `10.319` |
| `elapsed_sec` | 1 | `10.319` |

### Selected Parameters Fields (6 distinct keys)
| Key | Count |
|-----|-------|
| `selected_params` | 49 |
| `selected` | 49 |
| `selection` | 17 |
| `best_params` | 3 |
| `params` | 1 |
| `selection_score` | 1 |

### Selection Diagnostics Fields (5 distinct keys)
| Key | Count |
|-----|-------|
| `train_selected_sharpe` | 27 |
| `selection_wf_train_mean_sharpe` | 23 |
| `selection_table_top10` | 11 |
| `selection_wf_mean_sharpe` | 11 |
| `selection_score_wf_mean_sharpe` | 4 |

### OOS Metrics Fields (23 distinct keys)
| Key | Count |
|-----|-------|
| `oos_val_test` | 73 |
| `wf_stability_oos_over_train` | 42 |
| `benchmark_buy_hold_spy_oos` | 31 |
| `benchmark_passive_equal_weight_long_oos` | 18 |
| `oos_metrics` | 12 |
| `benchmark_oos_metrics` | 11 |
| `oos_diagnostics` | 9 |
| `benchmark_buy_hold_oos` | 7 |
| `oos_val_test_metrics` | 7 |
| `benchmark_equal_weight_oos` | 6 |
| `oos` | 6 |
| `gate_eval_oos_val_test` | 5 |
| `gate_evaluation` | 4 |
| `yearly_regime_oos` | 4 |
| `ablations_oos` | 3 |
| `gate_eval` | 3 |
| `benchmark_always_on_carry_oos` | 2 |
| `benchmark_passive_front_month_long_oos` | 2 |
| `wf_stability_ratio_oos_to_train` | 2 |
| `worst_regime_rolling252_sharpe_oos` | 2 |
| `worst_yearly_sharpe_oos` | 2 |
| `subperiod_oos` | 1 |
| `worst_regime_yearly_sharpe_oos` | 1 |

### Benchmark Comparison Fields (14 distinct keys)
| Key | Count |
|-----|-------|
| `benchmark_buy_hold_spy_oos` | 31 |
| `benchmark_p` | 23 |
| `benchmark_pvalue_one_sided` | 22 |
| `benchmark_comparison` | 20 |
| `benchmark_pvalue_two_sided` | 20 |
| `benchmark_passive_equal_weight_long_oos` | 18 |
| `benchmark_oos_metrics` | 11 |
| `benchmark` | 9 |
| `benchmark_buy_hold_oos` | 7 |
| `benchmark_equal_weight_oos` | 6 |
| `benchmark_always_on_carry_oos` | 2 |
| `benchmark_passive_front_month_long_oos` | 2 |
| `benchmark_vs_buy_hold_spy` | 2 |
| `benchmarks` | 2 |

### Worst-Regime Fields (6 distinct keys)
| Key | Count |
|-----|-------|
| `worst_regime_rolling252_sharpe` | 39 |
| `worst_regime_sharpe` | 4 |
| `worst_regime_rolling252_sharpe_oos` | 2 |
| `worst_yearly_sharpe_oos` | 2 |
| `worst_regime_yearly_sharpe` | 1 |
| `worst_regime_yearly_sharpe_oos` | 1 |

### Walk-Forward Stability Fields (9 distinct keys)
| Key | Count |
|-----|-------|
| `wf_stability_oos_over_train` | 42 |
| `wf_train_sharpe` | 42 |
| `selection_wf_train_mean_sharpe` | 23 |
| `wf_stability_ratio` | 23 |
| `selection_wf_mean_sharpe` | 11 |
| `selection_score_wf_mean_sharpe` | 4 |
| `wf_stability` | 3 |
| `wf_stability_ratio_oos_to_train` | 2 |
| `wf_stability_train` | 2 |

---

## Incomplete Runs (Missing `summary.json`)

| Directory | Contents | Likely Issue |
|-----------|----------|--------------|
| `nf_20261109_15_tax_loss_harvesting_20261110_025201/` | `grid.csv` only | Early termination |
| `nf_20261109_24_equity_risk_premium_20261109_223319/` | `grid.csv` only | Early termination |
| `nf_20261109_24_equity_risk_premium_20261109_223333/` | `grid.csv` only | Early termination |
| `nf_20261109_24_equity_risk_premium_20261109_223703/` | `grid.csv` only | Early termination |
| `nf_20261109_24_equity_risk_premium_20261109_223731/` | `grid.csv` (153B) | Truncated |
| `nf_20261109_26_etf_nav_arbitrage_20261109_234200/` | `grid.csv` only | Early termination |
| `nf_20261110_01_treasury_auction_20261110_045905/` | `auctions.csv`, `grid.csv` | Early termination |
| `nf_20261110_01_treasury_auction_20261110_045929/` | `auctions.csv`, `grid.csv` | Early termination |
| `nf_20261122_03_sp500_membership_priceleg_20261122_073618/` | `coverage.json` only | Coverage probe (Cycle 256), incomplete by design |
| `nf_20261122_03_sp500_membership_priceleg_20261122_142922/` | `coverage.json` only | Coverage probe (Cycle 256), incomplete by design |
| `nf_20261122_03_sp500_membership_priceleg_20261122_180103/` | `coverage.json` only | Coverage probe (Cycle 256), incomplete by design |
| `nf_20261125_01_sec13f_availability_20261125_055740/` | `coverage.json` only | EDGAR availability probe (Cycle 308), incomplete by design |

---

## Cache-Only Subdirectories (11)

These are data cache directories, not experiment runs:
- `nf_20261105_14_credit_regime/cache/`
- `nf_20261106_02_move_rates_vol/cache/`
- `nf_20261105_16_usd_macro/cache/`
- `nf_20261110_06_short_interest_20261110_cycle93/finra_cache/`
- `nf_20261105_18_concentration_rv/cache/`
- `nf_20261106_04_copper_gold/cache/`
- `nf_20261106_06_fxa_risk/cache/`
- `nf_20261106_01_miner_gold_rv/cache/`
- `nf_20261105_15_corr_regime/cache/`
- `nf_20261105_19_pead/cache/`
- `nf_20261106_05_btc_bond/cache/`

---

## Schema Standardization Proposal

### Required Fields (Must Be Present in Every `summary.json`)

```json
{
  "experiment_id": "string (UUID or timestamp-based)",
  "experiment_name": "string (human-readable)",
  "nf_id": "string (NF-YYYYMMDD-NN)",
  "hypothesis_id": "string (H###)",
  "timestamp_utc": "ISO 8601 UTC timestamp",
  "runtime_seconds": "float",
  "data": { "tickers": [], "rows": int, "start": "", "end": "", "train_end": "", "val_end": "", "oos_rows": int, "note": "" },
  "selected_params": { "param1": value, "param2": value },
  "selection": { "method": "walk_forward_sharpe", "folds": 4, "train_score": float },
  "oos_val_test": { "sharpe": float, "profit_factor": float, "max_drawdown": float, "trades": int, "periods": int, "total_return": float, "worst_regime_rolling252_sharpe": float },
  "benchmark_buy_hold_spy_oos": { "sharpe": float, "profit_factor": float, "max_drawdown": float, "trades": int, "periods": int, "total_return": float, "worst_regime_rolling252_sharpe": float },
  "ablations": { "random_signal_oos": {...}, "inverse_signal_oos": {...} },
  "gates": { "gate_name": { "threshold": float, "achieved": float, "passed": bool } },
  "gates_passed": int,
  "gates_total": int,
  "verdict": "PASS|REJECT",
  "verdict_reason": "string (e.g., '3/8 gates failed: Sharpe, WF stability, benchmark')",
  "perturbation_min_ratio": float,
  "walk_forward_stability_ratio": float,
  "information_ratio_vs_buy_hold": float,
  "benchmark_p_value": float,
  "src_qtr_changed": bool
}
```

### Migration Path

1. **Add schema validation test** in `tests/test_experiment_artifact_schema.py` that validates every `summary.json` against the required schema
2. **Update all experiment runners** to emit the standardized schema (using a shared `emit_summary()` helper in `qtr.tracking.experiment`)
3. **Backfill missing fields** for existing artifacts where data is recoverable (from `grid.csv`, experiment logs, or re-running)
4. **Archive incomplete runs** (12 directories without `summary.json`) to a separate location with a `_incomplete` suffix

---

## Recommendations

1. **Immediate:** Add a schema validation test to CI to prevent future inconsistency
2. **Short-term:** Create a shared `ExperimentSummary` dataclass in `qtr.tracking.experiment` that all runners use
3. **Medium-term:** Backfill historical artifacts to enable corpus-wide analysis
4. **Ongoing:** Treat the standardized schema as a frozen contract (like H51/H53/H55)

---

## Evidence

Audit script used:
```python
import json, os
from collections import Counter
all_keys = Counter()
for root, dirs, files in os.walk(".experiments/nf_runs"):
    if "summary.json" in files:
        with open(os.path.join(root, "summary.json")) as f:
            data = json.load(f)
        for k in data.keys():
            all_keys[k] += 1
```

Full key frequency table available in audit logs.

---

## Constraints Observed

- No modification to `src/qtr` source code
- No modification to frozen-contract tests or thresholds
- No commit/push
- Read-only audit of committed artifacts

---

**Next Action:** Implement schema validation test and shared `ExperimentSummary` dataclass in a future session (requires authorization to modify `src/qtr` and tests).