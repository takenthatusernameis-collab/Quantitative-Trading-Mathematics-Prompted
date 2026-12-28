# NEXT_TASK.md — Cycle 1192 (2026-12-28) — triggers re-checked, both unfired; tree clean; STOP awaiting maintainer action

- What changed: nothing this session. HEAD `4f6585f` == origin/main; `git fetch origin main` → `0 0`; working tree clean. H96/H97/H102 buy-hold binding already committed in `4f6585f`. Live `gates.yml` sha256 `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` = UNPATCHED (patched → `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`). H202 authorization still absent.

- State carried forward (verified prior cycle): focused `tests/test_legacy_executed_entries.py` → 74 passed / 0 failed; full suite excluding `tests/test_gates_workflow.py` → 5929 passed / 48 skipped / 0 failed at 100% coverage; `tests/test_gates_workflow.py` → 7 failed by design (live gates.yml UNPATCHED); `scripts/verify_hypothesis_inventory.py` → IN SYNC (H201).

- Precise next task:
  1. Re-check triggers: `git fetch origin main` (expect `0 0`); gates.yml sha256; H202 authorization.
  2. If workflow patch landed: run `pytest -q -W error tests/test_gates_workflow.py` (expect 7 passed) + `scripts/verify_gates_workflow_patch.py` → PATCH VERIFIED; then full suite with CI coverage flags (~5932/48/0).
  3. If H202 authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together; open H202 per `NEW_FAMILY_RESEARCH_REGISTER.md`.
  4. If neither fires: STOP — preserve tree; do not revert binding; do not fabricate H202; do not edit workflows or test_gates_workflow.py; do not land patch; await maintainer action.

- Do NOT Repeat: re-running unchanged suites; reverting H96/H97/H102 binding; fabricating H202; editing `.github/workflows/**` or `tests/test_gates_workflow.py`; pushing/landing workflow patch; re-probing exhausted sources.
