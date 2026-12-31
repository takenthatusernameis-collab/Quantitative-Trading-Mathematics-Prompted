# AGENTS.md

<!-- inventory-high-water-mark: H201 -->
**Current hypothesis inventory (authoritative; kept in sync with `HYPOTHESIS_SPEC.md` by
`scripts/verify_hypothesis_inventory.py` — which since Cycle 282 also guards the `README.md`
`H1–H<N>` range against the documented maximum — tested by
`tests/test_verify_hypothesis_inventory.py`):**
H1–H201: all executed H-IDs are REJECTed; H189 (gross profitability) was data-blocked only on the 100-name snapshot (28–29/100 companyfacts; 39 ever / 32 simultaneous on SEC frames + submissions) but is now measured EXECUTABLE on the broad S&P 500/400/600 universe — `scripts/probe_h189_broad_frames_coverage.py` (2026-12-31) finds 1,139 PIT-safe paired names / 496 simultaneous (`RevenueFromContractWithCustomerExcludingAssessedTax × CostOfGoodsAndServicesSold`), far above the 40-name minimum — H189 was executed on the broad universe in Cycle 1304 (2026-12-31) and REJECTed 4/8 (artifact `nf_20261231_02_h189_broad_gross_profitability_20261231_133453`; effective start 2013-03-29; OOS Sharpe +0.627, PF 1.112, worst-regime -0.941, benchmark p=0.416/IR=-0.363; inverse signal OOS -0.636 confirms the direction). The Cycle 1303 closure's per-CIK blocker was wrong: SEC XBRL `frames` does not serve `us-gaap/Assets` (HTTP 404), but the per-CIK `companyconcept` endpoint does — 1,415 CIK bundles and 1,494 price names, 1,124 names with triple revenue/cost/Assets observations, 489/493 simultaneous in CY2023. **Free-data equity/fund cross-section program CLOSED for new families (Cycle 313); H189 is no longer open.** Latest executed: H201 short-interest /
days-to-cover (FINRA Reg SHO short-volume ratio) cross-section REJECT 4/8 (Cycle 310
executed; artifact `.experiments/nf_runs/nf_20261125_02_short_interest_20261125_091617/`)
— OOS Sharpe +0.813 (train 0.308), passive equal-weight benchmark +0.558, 1499 tradeable
names; direction correct (inverse anti-pressure OOS -0.825) but fails Sharpe<1.0, PF<1.3,
worst-regime<0.3 and benchmark p=0.914/IR-0.048. Prior executed: H200 institutional flow /
13F holdings-change cross-section — REJECT 2/8 on the coverage-invalid 2026-11-25
artifact (Cycle 308; `.experiments/nf_runs/nf_20261125_01_institutional_flow_20261125_071915/`;
train grid all zeros → arbitrary tie-break), superseded by the 2026-12-27 coverage-valid
re-run REJECT 3/8 (OOS Sharpe -1.2445, 224 names, first signal 2015-07-31,
1676/1827 train days, best train Sharpe -0.2669,
`.experiments/nf_runs/nf_20261125_01_institutional_flow_h200_correction_20261227/`,
`coverage_enforced true`, `data_meta.json`; the old artifact remains coverage-invalid/superseded,
not deleted). Next unused
H-ID: H202 (requires maintainer-authorized paid/consensus data source; see `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313). When you execute a new hypothesis, bump the marker above and the spec together.

## Quick start
```bash
pip install -r requirements.txt
pip install -e . --no-deps
```

## Testing
```bash
python -m pytest -q
python -m pytest -q -W error  # as used in handoffs
```

## Lint and format
```bash
python -m ruff check src tests run_*.py scripts
python -m ruff format --check src tests run_*.py scripts
```

## Coverage
```bash
python -m pytest -q -W error --cov=qtr --cov-branch --cov-report=term-missing
```
Coverage is enforced at 100% for `src/qtr` (see `pyproject.toml`). The editable install above is required for `tests/test_generated_manifest_contract.py` and `pytest-cov`; without it the manifest contract tests skip and the 100% gate is not measured.

## Notes
- Source lives in `src/qtr/`; tests in `tests/`.
- Many experiment artifacts and reports are committed. Published numbers and gates are treated as frozen per handoff conventions.
- **Stale H-range claim (re-verified 2026-11-22, Cycle 250):** the lines below read "H1–H30 is exhausted" and "hypotheses through H84 are documented". Both are stale by ~165 hypotheses: the executed record is **H1–H197 exhausted/rejected** (H184 commodity term-structure carry REJECT 2/8, Cycle 215; H185 commodity open-interest positioning REJECT 1/8, Cycle 216; H186 commodity commercial hedging pressure REJECT 2/8, Cycle 219; H187 equity accounting accruals + asset growth REJECT 2/8, Cycle 231, artifact `nf_20261120_01_equity_accruals_20261120_062010`; H188 net share issuance / external financing REJECT 3/8, Cycle 233, artifact `nf_20261120_02_net_share_issuance_20261120_075812`; **H190 crypto perpetual funding/basis cross-section REJECT 1/8, Cycle 235**, artifact `nf_20261120_04_crypto_funding_carry_20261120_101548`; H191 equity value / book-to-price & cash-flow-yield cross-section REJECT 4/8, Cycle 245, artifact `nf_20261121_01_equity_value_20261121_144056`; H192 innovation intensity / R&D cross-section REJECT 3/8, Cycle 246, artifact `nf_20261121_02_innovation_intensity_20261121_174135`; **H193 beta-sorted cross-section / betting-against-beta REJECT 3/8, Cycle 247**, artifact `nf_20261121_03_bab_beta_20261121_184109` — BAB direction empirically inverted in this universe (inverse anti-beta OOS Sharpe +0.959, still < 1.0 gate); the WF-stability/perturbation "passes" are negative/negative-ratio artifacts, not robustness; **H194 stock-level coskewness / systematic skewness REJECT 2/8, Cycle 248**, artifact `nf_20261121_04_coskewness_20261121_194429` — coskewness direction empirically inverted in this universe (inverse anti-coskew OOS Sharpe +0.459, still < 1.0 gate); WF-stability negative (train +, OOS -), perturbation pass is negative-ratio artifact; **H195 stock-level price delay / market frictions (Hou-Moskowitz 2005) REJECT 2/8, Cycle 249**, artifact `nf_20261121_05_price_delay_20261121_214249` — delay direction NOT inverted (inverse anti-delay OOS Sharpe -0.094) but too weak on liquid mega-caps (train 0.78 → OOS 0.08; passive benchmark 1.128 dominates); the 2 passing gates (trades 101, maxDD -14.7%) are genuine, not artifacts; the all-or-nothing NaN-mask runner from commit c18a8c7 was fixed this cycle (per-stock valid-row estimation + calendar-index alignment) and the artifact regenerated), per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycles 215–249. **H189 (NF-20261120-03, gross profitability) was executed on the broad universe in Cycle 1304 and REJECTed 4/8** (artifact `nf_20261231_02_h189_broad_gross_profitability_20261231_133453`; effective start 2013-03-29; OOS Sharpe +0.627, PF 1.112, maxDD -6.1%, worst-regime -0.941, benchmark p=0.416/IR=-0.363; inverse OOS -0.636; 4/8 gates). The 100-name snapshot's 28–29/100 coverage was the limiting factor, not the source: the broad universe has 1,124 names with triple revenue/cost/Assets observations and 489/493 simultaneous in CY2023; Assets comes from the per-CIK `companyconcept` endpoint (the `frames` Assets 404 is a frames-API limitation, not a data-block). The SEC XBRL `companyfacts` API remains free, public and point-in-time (88/91 usable share observations, 50.75-day median filing lag; 9 measured share-count exclusions) — H187 and H188 failed as *mechanisms after costs*, not for lack of data. Do not re-conclude "queue exhausted" and do not re-declare PIT accounting fundamentals as blocked. Beta / systematic-risk cross-sections, coskewness / higher-moment cross-sections, and the yfinance close panel are likewise NOT data-blocked (H193 failed on mechanism direction, not data; H194 failed on mechanism direction, not data). Price-delay / market-friction cross-sections are likewise NOT data-blocked (H195 failed on mechanism *strength*, not data — the Hou-Moskowitz delay premium is a small/less-liquid-stock phenomenon largely absent in the most liquid mega-caps). **H196 stock-level share turnover / liquidity (trading-activity) cross-section REJECT 3/8, Cycle 250**, artifact `nf_20261122_01_share_turnover_20261122_003934` — the low-turnover / liquidity-premium (Datar-Naik-Radcliffe 1998) direction is empirically inverted in this survivorship-biased mega-cap universe (inverse anti-turnover OOS Sharpe +0.756 vs direct -0.774, both < 1.0 gate); the 3 "passing" gates are genuine trades (1907) plus negative/negative-ratio artifacts (wf-stability 0.893, perturbation min-ratio 1.197), not robustness; share turnover is NOT data-blocked — it failed on mechanism direction, not data (SEC XBRL share counts cover all 98 names).
- **Free-data availability corrections are durable.** "Data-blocked" classifications must name the source that was probed. FRED (Cycle 140), `data.binance.vision` public archives (Cycle 213), and the Chinese futures exchanges SHFE/INE/CZCE/CFFEX (Cycle 214, official daily per-contract settlement cross-sections) all serve data older registers declared unavailable; do not re-declare crypto funding rates, breakeven inflation, or commodity per-contract roll/contango as blocked. Probe tool: `scripts/probe_commodity_termstructure_availability.py` (4/4 sources usable 2026-11-18; coverage SHFE 2010→, CZCE 2015-12→, INE 2018-03→, CFFEX 2010-04→). Still-blocked sources are listed in the module docstring (Nasdaq/Quandl CHRIS 403+key-gated, CME 403 IP block, Yahoo single-contract 429, stooq JS challenge, LME 403, DCE 412).
- **"Network 429 / market data blocked" is FALSE (corrected 2026-11-22, Cycle 270).** The Cycles 257–269 handoffs recorded "Yahoo 429 → network blocked → research needs maintainer authorization" and ~15 cycles re-verified a blocked baseline. The 429 came from raw `urllib` probes sent with the **default Python User-Agent**, which Yahoo/SEC rate-limit. With a normal `User-Agent` the free sources are reachable: Yahoo chart, SEC `company_tickers.json`, FRED CSV all return **HTTP 200**, and the project's own yfinance-based `DataFetcher.fetch_yahoo` fetches a fresh series (verified AAPL/MSFT/AMZN Jan-2024, 21 rows each). A genuinely broader, higher-dispersion universe is reachable **for free**: `scripts/probe_broad_universe_availability.py` measures **1502 unique tickers** (S&P 500: 503, S&P 400: 400, S&P 600: 603; mega/mid/small cap) with **100% sampled daily-price coverage** (median 751 rows/name) → status REACHABLE (artifact `.cache/broad_universe_availability.json`, gitignored). Do NOT repeat the "authorize network" ask; a broader universe needs no authorization. Moving an existing signal to this broader universe is a directive-§2 *universe variant*, not a new family — the open research question is whether a **genuinely distinct** mechanism (not a re-test of H187–H198) survives on it.
- Do not treat parameter, timeframe, indicator, market, or universe variations as new strategy families. Build a mechanism-level lineage map and search for genuinely distinct return-generating mechanisms.
- **Cycle 271 (2026-11-22) lineage search:** the only genuinely-distinct, repo-new, free-data-feasible-in-principle mechanism not yet executed is the **market-cap size premium** (no H-ID sorts purely by market cap; distinct from H193 beta, H191 value, H196 turnover). It is only meaningful on the broad small/mid-cap universe, but it is **blocked by the PIT-shares data gap**: SEC XBRL shares outstanding are cached only for the 98-name S&P 100, `yfinance.Ticker.get_shares()` is unimplemented (`YFNotImplementedError`), and `Ticker.info['marketCap']` is current-only (lookahead). Fetching PIT shares for ~1502 names is a large, slow, rate-limited SEC XBRL fetch — not bounded for this session. **H199 is not assigned / not fabricated**; do not run another cross-section or discovery scan. See `NEXT_TASK.md` Cycle 271 for the full recommendation (maintainer authorization for PIT shares/universe data, or formally close the equity cross-section program).
- **Cycle 272 (2026-11-22) — the Cycle 271 "PIT-shares not bounded" blocker does NOT hold (durable correction).** The SEC **`frames`** API (`data.sec.gov/api/xbrl/frames/dei/EntityCommonStockSharesOutstanding/shares/{period}.json`) returns *every* reporting entity's shares-outstanding value for one quarter in a **single** request (~2717–4960 entities/request, ~0.2s). `scripts/probe_broad_universe_shares_availability.py` (new; tested by `tests/test_probe_broad_universe_shares_availability.py`, 22 offline tests) measures **1334/1502 = 88.8%** of the S&P 500/400/600 universe with **≥4 quarters** of PIT shares depth from just **12 requests** (median 11 quarters/name, 49761 entity-observations) → status **REACHABLE** at the documented 80% feasibility bar. So a market-cap **size cross-section (H199) is data-feasible** with a bounded, seconds-scale fetch (N quarters = N requests), NOT a per-CIK `companyfacts` crawl. This is the same class of durable free-data correction as FRED/Binance/Chinese-futures above: do **not** re-declare broad-universe PIT shares as blocked. **H199 executed** (Cycle 273): market-cap size premium on the broad S&P 500/400/600 universe REJECT 3/8, OOS Sharpe -0.366 (train 0.000), passive benchmark +0.462; 1346 tradeable names. Probe artifact: `.cache/broad_universe_shares_availability.json` (gitignored).
- **H199 runner/artifact state (corrected 2026-11-23, Cycle 278 — supersedes the Cycle 277
  "artifact not regenerated" note).** The Cycle 275 defect was **real for the original runner
  but is now fixed**: commit `74269b7` (2026-11-23 02:19 UTC) changed
  `run_nf_20261122_04_size_premium.py::build_size_weights` to initialise the weights frame to
  `np.nan` (then `weights.ffill().fillna(0.0)`), so books ARE held between monthly rebalances —
  the pre-registered behavior — and
  `tests/test_nf_20261122_04_size_premium.py::test_build_size_weights_holds_book_until_next_rebalance`
  pins it (23/23 pass). **The committed H199 artifact WAS regenerated in-tree Cycle 278**
  (commit `c8c5d55`, `summary.json` `timestamp_utc` 2026-11-23T05:01:23Z) by re-running the
  corrected runner on the cached price panel `.cache/size_premium/prices/price_panel.parquet`
  (28 MB, 1500 tickers) + a fresh 12-request SEC `frames` fetch (49761 entity-observations,
  verified reachable with a real User-Agent). The regenerated verdict is the **pre-registered
  monthly-hold size premium**, NOT the earlier 1-day-hold variant: **REJECT 3/8, OOS Sharpe
  +0.529** (train 0.000), passive equal-weight benchmark +0.462, 1346 tradeable names. The
  direction is confirmed (inverse size OOS -0.548, long-only small +0.456, long-only big
  -0.350) but the mechanism still fails 5/8 gates (Sharpe < 1.0, PF < 1.3, WF stability
  inf/0.0, worst-regime -1.359, benchmark p=0.575) and is dominated by the passive book
  (IR -0.250). The runner was **not** re-fixed — it was already correct; only the stale
  artifact was regenerated. See `NEXT_TASK.md` Cycle 278.
- **H199 evidence status (Cycle 1122/1124, 2026-12-26).** The committed H199 artifact
  (`nf_20261122_04_size_premium_20261123_004459`) is **coverage-invalid**, not a clean
  walk-forward: the original runner fetched only `frame_periods(12)` (CY2023Q4–CY2026Q3),
  so with the 90-day PIT lag the first usable refresh was 2024-03-31, after train_end
  2021-12-31 and val_end 2023-12-31; both windows had zero market-cap observations and the
  grid degenerated to zeros. Do not cite the committed OOS +0.529 / REJECT 3/8 as a clean
  result. `scripts/diagnose_h199_feature_coverage.py` flags this (`--strict` exits 1). The
  runner now supports `--frames 52 --require-coverage`, which anchors to the fixed sample end
  and preflight-guards the train/val coverage before running; that enablement is committed in
  `81d71e4` (2026-12-26) with 7 tests, and a live 52-quarter SEC frames probe on 2026-12-26
  returned 240,371 entity-observations / 13,086 entities, 1368/1501 names with any shares and
  1346/1501 with >=4 quarters (median 42), so the corrected path is data-feasible. The
  corrected re-run was executed in Cycle 1127 (2026-12-26) with `--frames 52
  --require-coverage` and is REJECT 4/8, OOS Sharpe +0.8219, 1363 tradeable names;
  `scripts/diagnose_h199_feature_coverage.py` reports `walk_forward_invalid: false`.
  The 12-frame artifact remains coverage-invalid and is superseded for validation, not
  deleted. See `NEXT_TASK.md` Cycle 1127.
- **H199 price-panel loader resumability (Cycle 1126; committed in `75dac1e`, the same commit that carries the corrected H199 artifact — `66110d8` is not an object in this clone).** The loader documented a
  "resumable cache" but wrote the panel only after all ~1501 tickers and refetched everything
  when any name was missing. It now checkpoints atomically every 25 tickers and on any exception,
  reuses a partial cache only when it spans the requested window, fetches only missing tickers,
  and reconciles coverage with the panel; +5 offline tests. Focused H199 42 passed (Cycle 1146);
  broader probe/schema/inventory/contract set 1304 passed / 4 skipped / 0 failed in this
  environment (skips: 1 known constant-position test + 3 manifest-contract skips for the
  missing generated manifest / ignored editable egg-info; 0 failures). No price-panel cache is
  present on disk (`.cache/size_premium/` is absent; `.cache/` contains only `data/`), so an
  authorized re-run must refetch the ~1494-ticker panel; the corrected re-run itself is complete
  (Cycle 1127); do not cite the 12-frame artifact as a clean REJECT.
- **Workflow patch sufficiency re-verified on the current tree (Cycle 1128, 2026-12-26).** With `patches/0001-gates-workflow-contract-fix.patch` applied in a temp worktree at HEAD `5ebd1e5`, the patched focused gate tests pass (26/26) and the full suite passes **5770 passed / 50 skipped / 0 failed** (7:58); the 2 extra skips vs the main-tree 48 are the two `tests/test_generated_manifest_contract.py` tests, which skip in a detached worktree lacking the ignored `src/qtr.egg-info/SOURCES.txt` (they pass in the main tree: 11/11). The live `gates.yml` sha is still `0ecc409b…` (patch NOT landed); the maintainer must land the patch with workflows-scoped credentials. Expected main-tree patched result ~5771/48/0.
- Preserve all existing statistical gates, protected-holdout rules, free-data preference, and 100% source coverage requirement.
- **`-W error` runner-import contract (fixed 2026-11-23, Cycle 278).** `tests/test_runner_import_contract.py::test_runner_is_importable` failed under `-W error` (the CI gate) for 3 frozen runners (`run_nf_20261105_19_pead.py`, `run_nf_20261107_29_avg_beta_regime.py`, `run_nf_20261109_30_tip_ief_inflation_spy.py`) because importing them pulls in `yfinance`, whose third-party `google.protobuf` import emits a `datetime.utcfromtimestamp` DeprecationWarning. Root cause diagnosed: the existing `tests/conftest.py::pytest_collection` filter scopes on `module="google\\.protobuf"`, but the warning's origin module is `google.protobuf.internal.well_known_types` and pytest's `-W error` filter takes precedence over conftest filters applied before collection, so the ignore never matched. Fix is a `@pytest.mark.filterwarnings` mark on the test itself (applied inside `catch_warnings_for_item`, after `-W error`, so it wins): `"ignore::DeprecationWarning:google.protobuf"` plus `"ignore:datetime.datetime.utcfromtimestamp:DeprecationWarning"`. Verified: `python -m pytest -q -W error tests/test_runner_import_contract.py` → 314 passed (was 311 passed / 3 failed); full suite `-W error` (excluding the 7 agent-unreachable `tests/test_gates_workflow.py`) → 4939 passed / 51 skipped, zero new escapes. Project code stays subject to `-W error`; only the third-party `google.protobuf` warning is ignored. No runner, frozen artifact, `src/qtr`, or gate was changed.
- **Workflow files are maintainer-managed and agent-unreachable.** `.github/workflows/**` is restored from `origin/main` after every session and excluded from staging (`.github/scripts/kilo-controller.sh`), and the repository GitHub App token has no `workflows` permission, so a committed workflow edit cannot reach `main`. Do not try to fix CI workflow content in a commit; capture it as an apply-ready patch under `patches/` and record the maintainer action in `NEXT_TASK.md`. Do not weaken the contract test that pins the workflow.
- **`tests/test_gates_workflow.py` is red on `origin/main` by design of this block.** As of 2026-11-13 it is the only failing test file; the fix is `patches/0001-gates-workflow-contract-fix.patch`.
