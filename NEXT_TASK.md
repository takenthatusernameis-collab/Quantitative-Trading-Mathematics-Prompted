# Next Task

## AUTHORITATIVE STATUS — Cycle 600 (2026-12-09): program CLOSED; both items maintainer-blocked. No agent-executable research work.

This file is the single authoritative handoff. Do NOT append per-cycle "verified, nothing changed" summaries — Cycles 587–599 did so (13 near-identical blocks, including duplicated Cycle 590/593 entries), which is the failed churn approach recorded below. Edit this file only when a maintainer signal or a substantive change is found.

### Verified first-hand

- **Cycle 600 sanctioned check** (`git fetch origin main`): `git rev-list --left-right --count origin/main...HEAD` → `0  0` (HEAD == origin/main); `git log HEAD..origin/main` empty; `git status --porcelain` empty before this edit → **no new maintainer commits, no authorization signal** (H-ID still H201). The `0  0` count is authoritative, not any specific hash — agent handoff commits move HEAD while remaining equal to origin/main.
- **Cheap deterministic invariants (Cycle 600, re-run):** `python scripts/verify_hypothesis_inventory.py` → IN SYNC (H201 == H201), exit 0. `git apply --check patches/0001-gates-workflow-contract-fix.patch` → exit 0. `python scripts/verify_gates_workflow_patch.py` → `PATCH VERIFIED`, resolves all 7 violations, exit 0.
- **Full baseline (Cycle 587, first-hand then; not re-run every cycle):** `tests/test_gates_workflow.py` → 7 failed (matches the 7 contract violations); `pytest --co -q` → 5087 tests collected, 0 errors (after `pip install -r requirements.txt` in a fresh session); ruff check + format clean (407 files); `scripts/backtest_perf_regression_gate.py` → PASSED; `tests/test_runner_import_contract.py` → 316 passed; `tests/test_experiment_artifact_schema.py` → 124 passed.
- No source/artifact/gate/research changed by agents. Tree unchanged vs origin/main apart from this handoff consolidation.

### Unresolved (maintainer action required)

1. **Land the workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` is verified to resolve all 7 `tests/test_gates_workflow.py` assertions. The agent cannot land it: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` from origin/main after every session and excludes those paths from staging; the repo-scoped GitHub App token has no `workflows` scope. Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`.
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted (Cycles 313/319; all sources probed incl. N-CEN false-premise resolution). Next unused H-ID = H202 (requires a maintainer-authorized paid/consensus source).

### Approaches already failed — do NOT repeat

- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; adding guard tests; churning handoff docs — make-work / control-marker commits. (Cycles 587–599 appended 13 such blocks in this file; Cycle 600 consolidates them away.)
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
3. **If neither is authorized:** free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards, do not re-probe data sources, do not fabricate H202, do not make an empty/control-marker commit, and do not append another session summary to this file.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization, plus the cheap inventory/patch invariants above. Cycle 600 re-confirmed: `0  0`, clean tree, no authorization signal. Program remains closed; both items still maintainer-blocked.

(End of file - total 38 lines)