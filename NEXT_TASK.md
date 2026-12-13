# Next Task

## AUTHORITATIVE STATUS — Cycle 606 (2026-12-12; item 1 corrected 2026-12-13): program CLOSED; both items maintainer-blocked. No agent-executable research work.

This file is the single authoritative handoff. Do NOT append per-cycle "verified, nothing changed" summaries and do NOT create new `HANDOFF_VERIFICATION_*.md` files — Cycles 587–599 appended 13 near-identical blocks to this file, and Cycles 601–603 then created 4 duplicate `HANDOFF_VERIFICATION_20261211*.md` files. Cycle 604 consolidated those duplicates away; Cycle 605 added a drift guard and executed every patch step end-to-end; Cycle 606 completes the one check Cycle 605 explicitly had not re-run (the full-suite baseline) instead of repeating focused checks. Edit this file only when a maintainer signal or a substantive change is found.

### Verified first-hand (Cycle 606; supersedes the Cycle 605 bullets where they overlap)

- **Sanctioned check** (`git fetch origin main`): `git rev-list --left-right --count origin/main...HEAD` → `0  0` (HEAD == origin/main); clean tree → **no new maintainer commits, no authorization signal** (H-ID still H201). The `0  0` count is authoritative, not any specific hash.
- **Full-suite baseline (Cycle 606, new):** `python -m pytest -q -W error --ignore=tests/test_gates_workflow.py` → **5030 passed, 51 skipped** (549s), zero failures. The `--ignore` excludes only the 7 known maintainer-blocked contract assertions in `tests/test_gates_workflow.py` (verified separately below: exactly those 7 fail, each naming a step/trigger the patch adds). No `TODO/FIXME/XXX/HACK` markers exist in `src tests scripts run_*.py`. This closes the "full baseline not re-run" caveat left by Cycle 605.
- **Cheap deterministic invariants:** `python scripts/verify_hypothesis_inventory.py` → IN SYNC (H201 == H201), exit 0. `git apply --check patches/0001-gates-workflow-contract-fix.patch` → exit 0. `python scripts/verify_gates_workflow_patch.py` → `PATCH VERIFIED`, resolves all 7 violations, exit 0. `tests/test_verify_hypothesis_inventory.py tests/test_verify_gates_workflow_patch.py` → **44 passed** under `-W error`. `ruff check` + `ruff format --check` clean (407 files).
- **Patch soundness (Cycle 605, unchanged):** every step the patch adds — real contract test against the patched workflow (7 passed), patched lint commands, perf regression gate (0.414s vs 5.0s), editable install with build isolation — was executed in throwaway copies, repo untouched. The drift guard `test_patched_live_workflow_passes_real_contract_test` pins the verifier against the real contract test.
- Dependencies in this session were already present (Python 3.14.4, pytest 9.2.0, ruff 0.17.7); a fresh session must still run `pip install -r requirements.txt` before collecting tests (see stale-193-errors note below).

### Unresolved (maintainer action required)

1. **Land the workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` is verified to resolve all 7 `tests/test_gates_workflow.py` assertions. The agent cannot land it: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` from origin/main after every session and excludes those paths from staging; the repo-scoped GitHub App token has no `workflows` scope. At HEAD (clean tree; `git fetch origin main` → `0  0`, re-verified 2026-12-13) the live `.github/workflows/gates.yml` is **unpatched**: `tests/test_gates_workflow.py` → **7 failed** under `-W error` (exactly the 7 assertions the patch adds); `python scripts/verify_gates_workflow_patch.py` → `PATCH VERIFIED`, not `CONTRACT SATISFIED`. (Cycle 606's in-tree application was working-tree-only and restored at session end — do not treat the live workflow as already patched; HANDOFF_CURRENT.md's "7/7 failures confirmed" is the HEAD state.) Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git add .github/workflows/gates.yml && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`.
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted (Cycles 313/319; all sources probed incl. N-CEN false-premise resolution). Next unused H-ID = H202 (requires a maintainer-authorized paid/consensus source).

### Approaches already failed — do NOT repeat

- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; creating a new `HANDOFF_VERIFICATION_*.md` per session; adding guard tests; churning handoff docs — make-work / control-marker commits. (Cycles 587–599 appended 13 such blocks here; Cycles 601–603 created 4 duplicate files; Cycle 604 consolidates both; Cycle 606's full run exists to close Cycle 605's open caveat, not as a repeatable ritual — do not re-run it.)
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope; a committed workflow change does not persist to origin/main.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Removing the committed `.cache/data` reproducibility cache — intentional per `fetcher.py`; not pollution.
- Empty-message / control-marker-only commits — not project progress.
- Re-attempting the N-CEN "heavier multi-exhibit parser" (Cycle 319: false premise — no data exhibit, no flow field).
- Treating the 193 `ModuleNotFoundError` collection errors as a regression — **STALE as of Cycle 559/560**: after `pip install -r requirements.txt` (required in a fresh session; deps are NOT preinstalled), `pytest --co` collects 5087 tests with ZERO errors. Do not chase this phantom problem; do not skip the install in a fresh env either.

### Next task (one precise item)

Await maintainer action on the two blocked items above:

1. **If the workflow fix is to land:** maintainer applies `patches/0001-gates-workflow-contract-fix.patch` and pushes `origin/main` (requires `workflows` token scope). Flips `tests/test_gates_workflow.py` from 7 failed → 7 passed on the remote.
2. **If a paid/consensus source is authorized:** bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract), open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
3. **If neither is authorized:** free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards, do not re-probe data sources, do not fabricate H202, do not make an empty/control-marker commit, do not append another session summary to this file, and do not create another `HANDOFF_VERIFICATION_*.md`. Leave this file unchanged.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization, plus the cheap inventory/patch invariants above. Cycle 606 re-confirmed: `0  0`, both items still maintainer-blocked, and the full suite (minus the 7 known contract failures) passes first-hand — 5030 passed, 51 skipped. Program remains closed.
