# Next Task

## AUTHORITATIVE STATUS — Cycle 487 (2026-11-29T19:46Z): program CLOSED; both items maintainer-blocked. No agent-executable work. Re-verified this session.

### This session's first-hand check (fresh evidence)
- `git rev-parse HEAD` → `29e3ff70c1b3f22df453328e429a9b51b7678445`; `git fetch origin main` → exit 0;
  `git rev-list --left-right --count origin/main...HEAD` → `0  0`. **HEAD is IN SYNC with origin/main
  (`29e3ff7`).** The Cycle 486 handoff's `0  1` / HEAD `e90f2ae` "1 commit ahead, unpushed" claim is now
  STALE — the controller pushed `e90f2ae` + the Cycle 486 handoff commit (`29e3ff7`) to `origin/main`.
  This Cycle 487 correction is a real, evidence-based state reconciliation (the prior central claim was
  factually wrong and would send the next agent chasing a phantom unpushed commit).
  **History note:** `57dfe2f` cited by older handoffs **does not exist** here (`git cat-file -t 57dfe2f` →
  "Not a valid object name"). Do NOT chase `57dfe2f`. Working tree was clean at session start.
- **Blocker 1 run-verified again (real + fix proven, not asserted):**
  `python -m pytest -q tests/test_gates_workflow.py` on the clean tree → **7 failed** (baseline, live
  `gates.yml`). `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED … resolves all 7
  violation(s)** (applies to a throwaway copy; worktree untouched). `git apply --check
  patches/0001-gates-workflow-contract-fix.patch` → exit 0 (still applies clean, still unapplied).
- **Blocker 2 valid:** `H202` absent from `HYPOTHESIS_SPEC.md` (max H-ID = H201; `AGENTS.md` marker H201).
  Next unused H-ID = H202 requires a maintainer-authorized paid/consensus data source
  (`NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319 — N-CEN flow evidenced a false premise, no free candidate remains).
- **Baseline otherwise healthy:** `python -m ruff check src tests run_*.py scripts` → All checks passed;
  `python -m ruff format --check …` → 407 files already formatted. No source, gate, runner, or frozen
  artifact changed this session. No TODO/FIXME/HACK markers in `src/`.

### Unresolved (maintainer action required — unchanged)
1. **Workflow contract patch** — `patches/0001-gates-workflow-contract-fix.patch` applies clean and is
   **run-verified this session** to flip `tests/test_gates_workflow.py` from 7 failed → 7 passed.
   Agent cannot land: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` after every session
   and excludes those paths from staging; the repo-scoped GitHub App token has no `workflows` scope.
   Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted
   (Cycles 313/319; all sources probed incl. N-CEN false-premise resolution).

### Approaches already failed — do NOT repeat
- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; adding
  guard tests; reconciling docs; churning handoff docs — make-work / control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Removing the committed `.cache/data` reproducibility cache — intentional per `fetcher.py`; not pollution.
- Empty-message / control-marker-only commits — not project progress.
- Re-attempting the N-CEN "heavier multi-exhibit parser" (Cycle 319: false premise — no data exhibit, no flow field).

### Next task (one precise item)
Await maintainer action on the two blocked items above:
- If paid/consensus source authorized: bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract),
  open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
- If not authorized: free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards,
  do not re-probe data sources, do not fabricate H202, do not re-run the suite/coverage, do not make an empty/control-marker commit.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization
(done this session: `0  0` — HEAD in sync at `29e3ff7`; no new maintainer commits; patch still applies clean).

(End)