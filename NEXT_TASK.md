# NEXT_TASK — Cycle 1305 (2026-12-31)

## What changed (Cycle 1304)
- **H189 executed on the broad universe and REJECTed 4/8.** Artifact:
  `.experiments/nf_runs/nf_20261231_02_h189_broad_gross_profitability_20261231_133453/`
  (`summary.json`, `grid.csv`, `data_meta.json`, `coverage.json`). Runner:
  `run_nf_20261231_02_h189_broad_gross_profitability.py`; tests:
  `tests/test_run_nf_20261231_02_h189_broad_gross_profitability.py` (10 passed).
- **Data-source correction (supersedes the Cycle 1303 closure).** SEC XBRL
  `frames` does not serve `us-gaap/Assets` (HTTP 404), but the per-CIK
  `companyconcept` endpoint does. The closure's "unbounded per-CIK crawl" was
  wrong: 1,415 Assets bundles and a 1,494-ticker price panel were fetched.
  1,124 names have triple revenue/cost/Assets observations; 489/493 are
  simultaneous in CY2023. Effective start 2013-03-29 (pre-2013 triple coverage
  2011=0, 2012=7, 2013=73; the pre-registered 2011-01-03 start extends to the
  first refresh with ≥40 names, per the H187 convention, recorded in the
  artifact).
- **Result.** OOS Sharpe +0.627 (train +0.266), PF 1.112, maxDD -6.1%,
  44,543 trades, worst-regime -0.941; passive benchmark +0.564
  (p=0.416, IR -0.363); inverse signal OOS -0.636 (direction confirmed,
  weak); perturbation min-ratio 0.630. Gates passed: trades, maxDD, WF
  stability, perturbation. Failed: Sharpe ≥ 1.0, PF ≥ 1.3, worst-regime ≥ 0.3,
  benchmark p/IR. Verdict REJECT 4/8. The mechanism is directionally correct
  but too weak and dominated by the passive book after costs.
- **Docs.** `HYPOTHESIS_SPEC.md` H189 section + Cycle 1304 block; stale
  Cycle 235/248/253 H189 data-blocked clauses marked superseded.
  `AGENTS.md` H189 marker updated; high-water remains H201.

## What was verified
- `python -m pytest -q tests/test_run_nf_20261231_02_h189_broad_gross_profitability.py -W error` → 10 passed.
- `python -m ruff check` / `ruff format --check` on the runner and test → clean.
- `python scripts/verify_hypothesis_inventory.py` → IN SYNC (high-water H201).
- Full re-run to a different artifact directory reproduces the committed
  summary exactly (all metrics/gates identical; only `timestamp_utc`/
  `runtime_sec` differ). The first run's final-print path bug and the
  `price_names_last` count were fixed; the clean artifact is
  `..._20261231_133453`. The empty/earlier `..._133016` and `..._133203`
  directories were removed.

## What remains / do not repeat
- **Do not re-run H189, re-probe the broad revenue×cost pair, or re-probe
  Assets via `frames`.** The execution and the 4/8 verdict are frozen; the
  result is reproducible and the closure was the error.
- **H202 requires maintainer-authorized paid/consensus data** (see
  `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313). Do not fabricate an H202
  result or a free-data substitute.
- The free-data equity/fund cross-section program is CLOSED for new families
  (Cycle 313). H189 is no longer open. High-water remains H201.
- Do not edit `.github/workflows/**` or `tests/test_gates_workflow.py`; the
  workflow patch is maintainer-managed.

## Next task (one precise assignment)
**Draft the H202 pre-registration and data-access request for
maintainer authorization; do not execute H202 without that authorization.**
Use the existing H201/H200 structure and the free-data-provenance rules:
state the required paid/consensus source, the exact fields/universe/sample,
the 8 gates, the pre-registered dates, and what will be done only after
approval. If no authorization is granted, formally close the free-data
equity/fund cross-section program and hand back with the H202 request as the
single open item. Do not create a new H-ID or a new runner until the
authorization and the pre-registration exist.

Evidence: H189 artifact `..._133453/summary.json` (REJECT 4/8),
`..._133453/coverage.json` (passes, effective start 2013-03-29),
`run_nf_20261231_02_h189_broad_gross_profitability.py`,
`tests/test_run_nf_20261231_02_h189_broad_gross_profitability.py`,
`HYPOTHESIS_SPEC.md` H189 Cycle 1304 block, `AGENTS.md` H189 marker.
