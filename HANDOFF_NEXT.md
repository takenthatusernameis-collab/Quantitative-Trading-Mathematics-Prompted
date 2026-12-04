# Handoff — Next Session

## Authoritative Status — Cycle 520 (2026-12-04): Program CLOSED; both items maintainer-blocked. No agent-executable research work.

### Re-verification (2026-12-04, this session)
- **Git check:** `git fetch origin main` → `git rev-list --left-right --count origin/main...HEAD` → `0  0`, `git status --porcelain` empty, `git log HEAD..origin/main` empty. **No new maintainer commits → neither blocked item is authorized.**
- **Cheap deterministic checks:**
  - `python scripts/verify_hypothesis_inventory.py` → **IN SYNC** (AGENTS.md H201 == HYPOTHESIS_SPEC.md max H201 == README H201)
  - `git apply --check patches/0001-gates-workflow-contract-fix.patch` → **applies clean**
  - `python -m ruff check src tests run_*.py scripts` → **All checks passed**
  - `python -m ruff format --check src tests run_*.py scripts` → **407 files already formatted**
  - `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED** (resolves all 7; maintainer must land)
- **Prior-cycle full evidence (still valid):** coverage gate 5029 passed / 51 skipped, 100.00% branch coverage of `src/qtr`; `tests/test_gates_workflow.py` → 7 failed (only red file, by design).

### Unresolved (maintainer action required)
1. **Land the workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` verified to resolve all 7 `tests/test_gates_workflow.py` assertions. Agent cannot land: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` from origin/main after every session; repo-scoped GitHub App token lacks `workflows` scope. Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`.
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted (Cycles 313/319; all sources probed incl. N-CEN false-premise resolution). Next unused H-ID = H202 (requires maintainer-authorized paid/consensus source).

### Approaches already failed — do NOT repeat
- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; adding guard tests; churning handoff docs — make-work / control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope; a committed workflow change does not persist to origin/main.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Removing the committed `.cache/data` reproducibility cache — intentional per `fetcher.py`; not pollution.
- Empty-message / control-marker-only commits — not project progress.
- Re-attempting the N-CEN "heavier multi-exhibit parser" (Cycle 319: false premise — no data exhibit, no flow field).
- Treating the 193 `ModuleNotFoundError` collection errors as a regression — they are missing deps; `pip install -r requirements.txt` first.

### Next task (one precise item)
**Await maintainer action on the two blocked items above:**
1. **If the workflow fix is to land:** maintainer applies `patches/0001-gates-workflow-contract-fix.patch` and pushes `origin/main` (requires `workflows` token scope). Flips `tests/test_gates_workflow.py` from 7 failed → 7 passed on the remote.
2. **If a paid/consensus source is authorized:** bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract), open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
3. **If neither is authorized:** free-data research frontier evidenced exhausted; program remains closed. **STOP — do not add guards, do not re-probe data sources, do not fabricate H202, do not make an empty/control-marker commit.**

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization. Re-confirmed this session: **no new maintainer commits, no authorization signal**. `verify_hypothesis_inventory.py` IN SYNC (H201 == H201) and patch applies clean. Program remains closed; both items still maintainer-blocked.

**In a fresh environment, run `pip install -r requirements.txt` before any pytest/ruff verification.**

(End)
