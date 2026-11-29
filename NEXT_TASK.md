# Next Task

## AUTHORITATIVE STATUS — Cycle 485 (2026-11-29T18:50Z): program CLOSED; both items maintainer-blocked. No agent-executable work. Re-verified this session.

### This session's first-hand check (fresh evidence)
- `git rev-parse HEAD` → `f0db34632fcc7f4c30c514b462354e6a712999dc`; `git fetch origin main` → exit 0;
  `git rev-list --left-right --count origin/main...HEAD` → `0  0`. **HEAD == origin/main, fully in sync.**
  **History note:** the repo in this environment is a single root commit `f0db346` (3308 files, incl. the
  intentional `.cache/data` reproducibility cache). The `57dfe2f` cited by earlier handoffs **does not exist**
  here (`git cat-file -t 57dfe2f` → "Not a valid object name"). Do NOT chase `57dfe2f`; treat `f0db346` as HEAD.
  Working tree clean.
- **Blocker 1 run-verified again (real + fix proven, not asserted):**
  `python -m pytest -q tests/test_gates_workflow.py` on the clean tree → **7 failed** (baseline).
  `git apply patches/0001-gates-workflow-contract-fix.patch` → exit 0; re-run → **7 passed**.
  `git checkout -- .github/workflows/` restored the tree; `git status --short` empty;
  `git apply --check` → exit 0 (patch still applies clean, still unapplied). So the patch is *run-verified*
  to resolve all 7 `tests/test_gates_workflow.py` assertions.
- **Blocker 2 valid:** `H202` absent from `HYPOTHESIS_SPEC.md` (max H-ID = H201). Next unused H-ID = H202
  requires a maintainer-authorized paid/consensus data source (`NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319).
- No source, gate, runner, or frozen artifact changed this session.

### Unresolved (maintainer action required — unchanged)
1. **Workflow contract patch** — `patches/0001-gates-workflow-contract-fix.patch` applies clean and is
   **run-verified this session** to flip `tests/test_gates_workflow.py` from 7 failed → 7 passed.
   Agent cannot land: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` after every session
   and excludes those paths from staging; the repo-scoped GitHub App token has no `workflows` scope.
   Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted
   (Cycles 313/319; all sources probed).

### Approaches already failed — do NOT repeat
- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; adding
  guard tests; reconciling docs; churning handoff docs — make-work / control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Removing the committed `.cache/data` reproducibility cache — intentional per `fetcher.py`; not pollution.
- Empty-message / control-marker-only commits — not project progress.

### Next task (one precise item)
Await maintainer action on the two blocked items above:
- If paid/consensus source authorized: bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract),
  open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
- If not authorized: free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards,
  do not re-probe data sources, do not fabricate H202, do not re-run the suite/coverage, do not make an empty/control-marker commit.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization
(done this session: `0  0`; patch still applies clean).

(End)