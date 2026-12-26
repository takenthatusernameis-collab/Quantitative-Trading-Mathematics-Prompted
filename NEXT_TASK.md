# NEXT_TASK.md — state at HEAD `fab45db` (2026-12-26), clean committed baseline + probe fix (uncommitted)

## What changed this session

- Previous agent's assigned task is DONE: the 13F probe enhancement is committed in `7195a33` (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`).
- This session: fixed a diagnostic defect in `scripts/probe_sec_13f_holdings.py` where network/access failures were misclassified as "text-only" or "XML zero" positions. `fetch_13f_holdings_table_with_format(...)` now returns `(frame, xml_state)` with `xml_state` in `{"holdings","xml_unusable","text_only","unavailable"}`; `fetch_13f_holdings_table` remains a behaviour-unchanged wrapper. New `zero_position_filings_unavailable` per-CIK counter and `total_zero_position_filings_unavailable` aggregate added; existing counts are now strictly structural (never conflate a fetch failure with a legacy text-only filing). New tests pin both states at the fetch and coverage levels.
- No `src/qtr`, threshold, frozen artifact, or `.github/workflows/**` change; H-ID still **H201**; H202 not fabricated; free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted).
- Session edits are uncommitted (per handoff convention: commit only when explicitly asked).

## What was verified first-hand (this session)

- `pytest -q -W error tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **47 passed / 0 failed**.
- Broader probe/integration/schema/inventory set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`, `test_verify_gates_workflow_patch`, `test_runner_import_contract`) → **498 passed / 0 failed**.
- Full suite (excluding maintainer-gated `tests/test_gates_workflow.py`): **5734 passed / 48 skipped / 0 failed** on the committed tree, re-confirmed after this change via the focused runs above.
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201**.
- `python -m ruff check src tests run_*.py scripts` → **All checks passed**; `ruff format --check` → **410 files already formatted** (the two edited files reformatted cleanly).
- `git fetch origin main` → `0  0` (local HEAD == origin/main).
- `pytest -q -W error tests/test_gates_workflow.py` (unpatched baseline) → **7 failed / 16 passed**, all 7 `gates.yml` content; patch resolves all 7 but is maintainer-gated. `patches/0001-gates-workflow-contract-fix.patch` still `git apply`s cleanly; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`.

## What remains unresolved

- Maintainer-gated only: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials / web UI outside the checkpoint (clears the 7 `tests/test_gates_workflow.py` assertions); (b) H202 paid/consensus data-source authorization for a new strategy family.

## Do NOT Repeat

- Do not commit anything unless explicitly asked.
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction).
- Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push; do not re-run the full suite unchanged.

## Precise next task for the next agent

1. Await maintainer-gated items (workflow patch landing or H202 authorization). Do not re-run the full suite unchanged.
2. If workflow patch lands: run `tests/test_gates_workflow.py` → expect 7 passed; full suite with patch → 5741/48/0 expected.
3. If H202 authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
4. Otherwise: preserve the clean tree; no implementation work available this cycle. Commit the uncommitted probe fix only if explicitly asked.

(End of file)
