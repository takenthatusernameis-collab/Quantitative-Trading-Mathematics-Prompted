# NEXT_TASK.md — Cycle 1190 (2026-12-28) — maintainer triggers re-checked, both unfired; tree clean; STOP awaiting maintainer action

- What changed (working tree): nothing. HEAD `0323581` == origin/main `0323581` (Cycle 1189 content already committed in `1c4f70b`: `HYPOTHESIS_SPEC.md` H166/H167 buy-hold DD `-17.97%` correction + `tests/test_legacy_executed_entries.py` buy-hold ablation binding). `git status --porcelain` empty; `git rev-list --left-right --count origin/main...HEAD` → `0 0`.

- Trigger re-check (first-hand this session):
  - `git fetch origin main` → up to date, `0 0`.
  - live `.github/workflows/gates.yml` sha256 `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` = UNPATCHED (patched → `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`).
  - H202 paid/consensus authorization still absent (per Cycle 1189 record; no maintainer action observed).
  - Neither fired.

- State carried forward (verified in Cycle 1189, not re-run unchanged this session per the no-ritual rule):
  - Focused `pytest -q -W error tests/test_legacy_executed_entries.py` → 71 passed / 0 failed.
  - Full suite excluding `tests/test_gates_workflow.py` → 5926 passed / 48 skipped / 0 failed.
  - `ruff check` / `ruff format --check` clean; `scripts/verify_hypothesis_inventory.py` → IN SYNC (H201).
  - `tests/test_gates_workflow.py` → 7 failed by design (live gates.yml UNPATCHED).

- What remains unresolved: both maintainer triggers (workflow patch land; H202 authorization).

- Precise next task for the next agent:
  1. Re-check the two maintainer triggers before any work: `git fetch origin main` → expect `0 0`; live gates.yml sha256 (`0ecc409b…` UNPATCHED; patched → `62bd6f94…`); H202 authorization.
  2. If the workflow patch landed (sha256 → `62bd6f94…`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) and `scripts/verify_gates_workflow_patch.py` → PATCH VERIFIED / 0 violations, then the full suite with CI coverage flags.
  3. If H202 is authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open H202 per `NEW_FAMILY_RESEARCH_REGISTER.md`.
  4. If neither fires: **STOP** — preserve the tree (do NOT revert the `-17.97%` spec lines or the new test), do NOT re-run unchanged focused/full suites as a substitute for work, do NOT fabricate H202 or a new equity cross-section, do NOT modify frozen H199/H200 artifacts/verdicts, do NOT edit `.github/workflows/**` or `tests/test_gates_workflow.py` in a commit, do NOT push/land the workflow patch, do NOT re-probe exhausted sources (H199 12-frame / H189 frames < 40-name minimum), and await maintainer action.

- Do NOT Repeat: do not re-run unchanged focused/full suites as a substitute for work; do not modify frozen H199/H200 artifacts/verdicts; do not edit `.github/workflows/**` or `tests/test_gates_workflow.py` in a commit; do not push/land the workflow patch; do not fabricate H202 or a new equity cross-section; do not re-probe exhausted sources; do not revert the two `-17.97%` spec lines or delete the new buy-hold test.
