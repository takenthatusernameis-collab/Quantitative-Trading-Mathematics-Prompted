# Next Task

## AUTHORITATIVE STATUS — Cycle 478 (2026-11-29T07:25Z): program CLOSED; both items maintainer-blocked. No agent-executable work.

### This session's first-hand check (NEW evidence vs prior handoffs)
- `git fetch origin main` → exit 0; `git rev-list --left-right --count origin/main...HEAD` → `0  0`.
  `HEAD` == `origin/main` == `0056de3`. **HEAD advanced `965d404`→`0056de3` since the Cycle 477
  handoff via 6 empty-message commits touching ONLY handoff docs** (`HANDOFF_NEXT_AGENT.md`,
  `HANDOFF_SESSION_END.md`, `NEXT_TASK.md`; `git diff --stat 965d404..0056de3` = 3 doc files,
  no `src/`/`tests/`/`run_*.py`/`scripts/` change). **No maintainer commit landed** (no workflow
  patch applied, no H202 source authorized) — the new commits are handoff churn, not progress.
- `git apply --check patches/0001-gates-workflow-contract-fix.patch` → exit 0 (**applies clean, not applied** → blocker 1 valid).
- `H202` absent from `HYPOTHESIS_SPEC.md` (count 0) → blocker 2 valid.
- `tests/test_verify_hypothesis_inventory.py` + `tests/test_runner_import_contract.py` → 344 passed; `ruff check` clean (407 files formatted); `verify_hypothesis_inventory.py` IN SYNC H201 (exit 0).
- `git status --short` → empty; code unchanged.

### Unresolved (maintainer action required — unchanged)
1. **Workflow contract patch** — `patches/0001-gates-workflow-contract-fix.patch` applies clean and resolves all 7 `tests/test_gates_workflow.py` assertions. Agent cannot land: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` after every session and excludes those paths from staging; the repo-scoped GitHub App token has no `workflows` scope.
   Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted (Cycles 313/319; all sources probed).

### Approaches already failed — do NOT repeat
- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; adding guard tests; reconciling docs; churning handoff docs — make-work / control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Empty-message / control-marker-only commits — not project progress.

### Next task (one precise item)
Await maintainer action on the two blocked items above:
- If paid/consensus source authorized: bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract), open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
- If not authorized: free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards, do not re-probe data sources, do not fabricate H202, do not re-run the suite/coverage, do not make an empty/control-marker commit.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization (done this session: `0  0`; patch still applies clean).

(End)