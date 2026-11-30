# Next Task

## AUTHORITATIVE STATUS — Cycle 494 (2026-11-30): program CLOSED; both items maintainer-blocked. No agent-executable research work.

### Cycle 494 fresh re-verification (independent, this session — block persists)
- `git fetch origin main` then `git rev-list --left-right --count origin/main...HEAD` → `0  0`
  (HEAD `4e975c4` in sync with `origin/main`; the only commits past the Cycle-493 handoff `b436cf2`
  are an empty-message commit + a `HANDOFF_SESSION_END.md` edit — handoff-doc churn, no source change).
  No new maintainer commits → neither blocked item is authorized.
- First-hand this session: `ruff check` + `ruff format --check` clean (407 files); only red test file is
  `tests/test_gates_workflow.py` (7 failed, the known maintainer-blocked item); `src/qtr` has **0**
  TODO/FIXME/XXX/HACK markers; `scripts/verify_hypothesis_inventory.py` → IN SYNC (H201 == H201).
- Deps present in this env (`numpy/pandas/scipy/sklearn/pyarrow/yfinance` import OK); the
  Cycle 492 "193 collection errors" gotcha does NOT apply here. Full suite NOT re-run (make-work;
  no source changed this session, so the documented 5029-passed/51-skipped baseline is preserved).

### New, durable finding this session (fresh environment gotcha — prevents a wasted cycle)
- A fresh checkout in this environment has **no runtime dependencies installed**. Running `pytest`
  before `pip install -r requirements.txt` yields **193 collection errors** of the form
  `ModuleNotFoundError: No module named 'numpy'` (numpy/pandas/scipy/sklearn/pyarrow/yfinance/...).
  These look like a mass regression but are **purely missing deps**, not a code defect.
- **Fix (documented quick-start):** `pip install -r requirements.txt` (Python 3.14.4 here; all wheels
  resolved). After install the suite is green: `python -m pytest -q --ignore=tests/test_gates_workflow.py`
  → **5029 passed, 51 skipped** (546 s). The 51 skips are by-design (qtr not installed as a
  distribution; H51 container-invariance conventions; buy-and-hold constant position).
- **Do not misdiagnose the 193 collection errors as a regression.** Install deps first, then run.

### First-hand verification this session (fresh evidence, this environment)
- **Git:** HEAD `337a132` in sync with `origin/main` (`git rev-list --left-right --count origin/main...HEAD` → `0  0`). No new maintainer commits.
- **Lint/format:** `python -m ruff check src tests run_*.py scripts` → All checks passed; `ruff format --check …` → 407 files already formatted.
- **Item 1 (maintainer-blocked, by design):** `pytest tests/test_gates_workflow.py` → **7 failed** (only red file). `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED** — `patches/0001-gates-workflow-contract-fix.patch` applies to a throwaway copy of the live gates.yml and resolves all 7 violations; worktree untouched.
- **Item 2 (maintainer-blocked):** H202 absent from `HYPOTHESIS_SPEC.md` (max H-ID = H201; `AGENTS.md` marker H201). Next unused H-ID = H202 requires a maintainer-authorized paid/consensus source (`NEW_FAMILY_RESEARCH_REGISTER.md` Cycles 313/319 — N-CEN flow evidenced a false premise; no free candidate remains).
- No source, gate, runner, or frozen artifact changed this session.

### Unresolved (maintainer action required)
1. **Land the workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` is verified to resolve all 7 `tests/test_gates_workflow.py` assertions. The agent cannot land it: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` from origin/main after every session and excludes those paths from staging; the repo-scoped GitHub App token has no `workflows` scope. Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`.
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted (Cycles 313/319; all sources probed incl. N-CEN false-premise resolution).

### Approaches already failed — do NOT repeat
- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; adding guard tests; churning handoff docs — make-work / control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope; a committed workflow change does not persist to origin/main.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Removing the committed `.cache/data` reproducibility cache — intentional per `fetcher.py`; not pollution.
- Empty-message / control-marker-only commits — not project progress.
- Re-attempting the N-CEN "heavier multi-exhibit parser" (Cycle 319: false premise — no data exhibit, no flow field).
- **New:** treating the 193 `ModuleNotFoundError` collection errors as a regression — they are missing deps; `pip install -r requirements.txt` first.

### Next task (one precise item)
Await maintainer action on the two blocked items above:
1. **If the workflow fix is to land:** maintainer applies `patches/0001-gates-workflow-contract-fix.patch` and pushes `origin/main` (requires `workflows` token scope). Flips `tests/test_gates_workflow.py` from 7 failed → 7 passed on the remote.
2. **If a paid/consensus source is authorized:** bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract), open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
3. **If neither is authorized:** free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards, do not re-probe data sources, do not fabricate H202, do not make an empty/control-marker commit.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization (done this session, Cycle 494: `0  0` — HEAD `4e975c4` in sync; no new maintainer commits). **In a fresh environment, run `pip install -r requirements.txt` before any pytest/ruff verification.**

(End)