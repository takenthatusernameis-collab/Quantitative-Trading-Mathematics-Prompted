# Handoff — Next Session: Program CLOSED; both items maintainer-blocked

## Verified State (Cycle 519, 2026-12-04, second session same day)

### Git & Inventory
- `git fetch origin main` → `git rev-list --left-right --count origin/main...HEAD` → `0  0`
- `git status --porcelain` → empty
- **No new maintainer commits** since last verification
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC** (AGENTS.md H201 == HYPOTHESIS_SPEC.md max H201 == README H201)

### Code Quality
- `ruff check src tests run_*.py scripts` → **All checks passed**
- `ruff format --check src tests run_*.py scripts` → **407 files already formatted**

### Contract Tests
- `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED**: `patches/0001-gates-workflow-contract-fix.patch` applies cleanly and resolves all 7 `test_gates_workflow.py` violations
- `python -m pytest -q tests/test_gates_workflow.py` → **7 failed** (by design; only red file)
- `python -m pytest -q tests/test_verify_hypothesis_inventory.py tests/test_runner_import_contract.py` → **344 passed**

### Program Status
- **Free-data research frontier EVIDENCED EXHAUSTED** (Cycles 313/319; all sources probed including N-CEN false-premise resolution)
- **H1–H201 exhausted/rejected**; H189 data-blocked
- **Next unused H-ID: H202** (requires maintainer-authorized paid/consensus source per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313)

## Unresolved (Maintainer Action Required)

1. **Land workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` verified to resolve all 7 `test_gates_workflow.py` assertions. Agent cannot land: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` from origin/main after every session; repo-scoped GitHub App token lacks `workflows` scope.
   - **Maintainer action**: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`

2. **Paid/consensus source authorization for H202** — pending maintainer decision.

## Approaches Already Failed — Do NOT Repeat
- Re-running full suite / coverage gate as deliverable; appending "verified, nothing to do" blocks; churning handoff docs
- Fabricating H202 or running another equity cross-section / discovery scan on exhausted universe
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope
- Re-declaring data sources "blocked" without named-source probe (all probed)
- Removing committed `.cache/data` reproducibility cache — intentional per `fetcher.py`
- Empty-message / control-marker-only commits
- Re-attempting N-CEN "heavier multi-exhibit parser" (Cycle 319: false premise — no data exhibit, no flow field)
- Treating `ModuleNotFoundError` collection errors as regression — missing deps; `pip install -r requirements.txt` first

## Next Task (Single Precise Item)
**Await maintainer action on the two blocked items above:**

1. **If workflow fix lands**: maintainer applies patch and pushes `origin/main` → flips `test_gates_workflow.py` from 7 failed → 7 passed on remote
2. **If paid/consensus source authorized**: bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract), open new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202
3. **If neither authorized**: free-data research frontier evidenced exhausted; program remains CLOSED. **STOP** — do not add guards, do not re-probe data sources, do not fabricate H202, do not make empty/control-marker commit

## Sanctioned Verification
Single bounded `git fetch origin main` to check for maintainer authorization:
```bash
git fetch origin main && git rev-list --left-right --count origin/main...HEAD
```
If `0  0` and `git status --porcelain` empty → no new maintainer commits, no authorization signal.

**In fresh environment: `pip install -r requirements.txt` before any pytest/ruff verification.**

---

*End of handoff — Cycle 519 (2026-12-04, second session same day)*