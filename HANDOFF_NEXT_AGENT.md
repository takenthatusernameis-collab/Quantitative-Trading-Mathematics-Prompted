# Next Agent Task — 2026-12-13 (Cycle 607)

## Task
1. Sanctioned check: `git fetch origin main` + `git rev-list --left-right --count origin/main...HEAD`.
   - Non-zero → maintainer pushed → re-verify which blocked item landed (below).
   - `0 0` → research program remains CLOSED. Do not fabricate H202, re-probe sources, or churn handoffs. The only agent-executable work is a bounded src fix with a first-hand reproduction — first candidate (explorer-reported, NOT Cycle-607-verified): `validate_strategy` non-finite thresholds in `src/qtr/validation/statistics.py` reportedly manufacture `all_pass` (see `NEXT_TASK.md` item 3). Reproduce first; fix only if confirmed.

## Context
- Program CLOSED (Cycle 313). H1–H201 exhausted/rejected; H189 data-blocked. Next unused H-ID: H202 (requires maintainer-authorized paid/consensus source).
- `NEXT_TASK.md` is the single authoritative handoff.

## Blocked Items (Maintainer Action Required)
1. **Land workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` verified to resolve all 7 `test_gates_workflow.py` failures. Agent cannot land (controller restores workflows; token lacks `workflows` scope).
2. **Paid/consensus source authorization for H202** — pending maintainer.

## Done This Session (Cycle 607)
- **Bug fix:** unique-but-unsorted DatetimeIndex panels produced time-reversed look-ahead signals in all 8 baseline builders (`_canonicalize_price_panel` sorted only on duplicates), and `log_dataframe` diverged from the engine on such frames. Both now mirror the engine condition (duplicates OR non-monotonic DatetimeIndex → keep-first + sort). Repro before fix: MA 82/120 cells differed vs ascending.
- Evidence: affected test files 266 passed (`-W error`); engine/causality chunk 159 passed/1 skipped; changed modules 100% line+branch coverage (subset); ruff clean; inventory IN SYNC (H201); patch verified; sanctioned fetch `0 0` before fix commit.
- Full suite not re-run (Cycle 606 baseline stands; change is a no-op on sorted clean panels).

## Do NOT Do
- Fabricate H202 or run another cross-section/discovery scan
- Edit `.github/workflows/**` in a commit; make empty/control-marker commits
- Re-probe data sources, add guard tests for their own sake, or append "verified" summaries
