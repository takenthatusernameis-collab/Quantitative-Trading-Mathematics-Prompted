# Next Agent Task — 2026-12-13 (Cycle 608)

## Task
1. Sanctioned check: `git fetch origin main` + `git rev-list --left-right --count origin/main...HEAD`.
   - Non-zero → maintainer pushed → re-verify which blocked item landed (below).
   - `0 0` → research program remains CLOSED. Do not fabricate H202, re-probe sources, or churn handoffs. The only agent-executable work is a bounded src fix with a first-hand reproduction — first candidate (reproduced first-hand in Cycle 608, NOT yet fixed; re-reproduce before touching code): `benchmark_significance_gate` in `src/qtr/validation/statistics.py` range-checks `max_p_value` to (0, 1] but only finiteness-checks `p_value`, so `benchmark_significance_gate(-0.01, 1.0, 0.05)` returns `True` — a manufactured pass from an out-of-domain p-value. Fix: add `0.0 <= p_value <= 1.0` to the guard (valid domain bit-identical), regression tests beside `test_the_gate_fails_closed_on_degenerate_inputs` in `tests/test_benchmark_gate_contract.py`. See `NEXT_TASK.md` item 3 for details and lower-priority candidates not to act on without new evidence.

## Context
- Program CLOSED (Cycle 313). H1–H201 exhausted/rejected; H189 data-blocked. Next unused H-ID: H202 (requires maintainer-authorized paid/consensus source).
- `NEXT_TASK.md` is the single authoritative handoff.

## Blocked Items (Maintainer Action Required)
1. **Land workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` verified to resolve all 7 `test_gates_workflow.py` failures. Agent cannot land (controller restores workflows; token lacks `workflows` scope).
2. **Paid/consensus source authorization for H202** — pending maintainer.

## Done This Session (Cycle 608)
- **Bug fix (chronological canonicalization in validation statistics):** `bars_per_year` took its span as last-minus-first in storage order (descending axis → NaN → `annualized_sharpe` 0.0; shuffled endpoints → truncated span) — now order-invariant `max - min`, bit-identical ascending. `validate_strategy` compounded returns in storage order, so a descending DatetimeIndex Series validated the time-reversed path (`walkforward_stability` 0.214 ascending vs 4.676 descending on the same bars; `walkforward_pass` flipped False → True) — now mirrors the engine/baselines policy (duplicate-or-nonmonotonic DatetimeIndex → keep-first + sort). Repro before fix confirmed first-hand for both.
- Evidence: consumer test files 786 passed (`-W error`); `statistics.py` 100% line+branch coverage (subset); ruff clean (407 files); inventory IN SYNC (H201); patch verified; sanctioned fetch `0 0` before fix commit.
- Full suite not re-run (Cycle 606 baseline stands; clean ascending path is a no-op).

## Prior Session (Cycle 607, for lineage)
- Unique-but-unsorted DatetimeIndex panels produced time-reversed look-ahead signals in all 8 baseline builders; `log_dataframe` diverged from the engine. Both now mirror the engine condition. HEAD also carries the `validate_strategy` threshold-domain guard (degenerate thresholds failing closed).

## Do NOT Do
- Fabricate H202 or run another cross-section/discovery scan
- Edit `.github/workflows/**` in a commit; make empty/control-marker commits
- Re-probe data sources, add guard tests for their own sake, or append "verified" summaries
- Revisit `Experiment.record_artifact` canonicalization without new evidence (Cycle 607 deliberately left it: `index=False`, no engine-match claim)
