# NEXT_TASK.md — Cycle 1197 (2026-12-28) — state preserved; both triggers unfired; STOP

- What changed: no project content. First-hand re-anchor at `HEAD == origin/main == a04bcb721ef8b6900ba6ebf6f238b53648509c31`; `git status --porcelain` empty; `git rev-list --left-right --count origin/main...HEAD` → `0 0` (no new maintainer commits). Tree unchanged vs origin/main. `gates.yml` still UNPATCHED (sha `0ecc409b…`; patched would be `62bd6f94…`); `scripts/verify_gates_workflow_patch.py` → PATCH VERIFIED (0 violations, 7 resolved) but unlandable by bot token (workflows-scope HTTP 403).
- Triggers (first-hand): no maintainer commit on `origin/main`; `gh pr list --state open` and `gh issue list --state open` → empty; H202 paid/consensus authorization still absent. Neither fired.
- What remains unresolved: both maintainer actions (land the workflow patch with `workflows`-scoped credentials; authorize a paid/consensus source for H202). The patch is unlandable by the bot token (deterministic 403; controller restores `.github/workflows/**` from origin/main each session).
- Precise next task:
  1. If the maintainer lands the workflow patch (sha256 → `62bd6f94…`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) + `scripts/verify_gates_workflow_patch.py` → PATCH VERIFIED; then full suite with CI coverage flags (~**5932/48/0**).
  2. If H202 is authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together; open H202 per `NEW_FAMILY_RESEARCH_REGISTER.md`.
  3. If commit/push authorization is granted: commit only handoff docs (metadata-only, not project progress) and push so the next session starts from the updated `origin/main`; otherwise leave the tree clean and re-anchor.
  4. If neither fires: **STOP** — preserve the clean tree; do not fabricate H202; do not edit `.github/workflows/**` or `tests/test_gates_workflow.py`; do not land the patch with the bot token; do not re-run unchanged suites; do not append another "verified, nothing to do" block; do not make empty/control-marker-only commits.
- Free-data program status: CLOSED (Cycle 313). H1–H201 exhausted/rejected; H189 data-blocked. Next unused H-ID: H202 (requires maintainer-authorized paid/consensus source; see `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313).
- Prior Cycle 1196 verified (not repeated): focused `tests/test_legacy_executed_entries.py` 74/0; `verify_hypothesis_inventory.py` IN SYNC (H201); `backtest_perf_regression_gate.py` PERF GATE PASSED; full suite ex `test_gates_workflow.py` green; `test_gates_workflow.py` 7 failed = exactly the maintainer-blocked contract assertions.

(End of file)
