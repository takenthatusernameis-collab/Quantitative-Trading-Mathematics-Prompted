# NEXT_TASK.md — state at HEAD `e502dc8` (2026-12-26), clean baseline + handoff-doc edits

## What changed this session

- Previous agent's assigned task is DONE: the 13F probe enhancement is committed in `7195a33` (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`, docs-only touch-ups to `NEXT_TASK.md`/`HANDOFF_NEXT_SESSION.md`). HEAD `e502dc8` is docs-only on top of `7195a33`; the committed baseline is clean. This session's edits are handoff-doc-only and intentionally uncommitted.
- `fetch_13f_holdings_table_with_format(...)` returns `(frame, has_xml_candidates)`; per-CIK and aggregate `zero_position_filings_text_only` / `zero_position_filings_with_xml_info_table` reported; `fetch_13f_holdings_table` remains a behaviour-unchanged wrapper.
- No `src/qtr`, threshold, frozen artifact, or `.github/workflows/**` change; H-ID still **H201**; H202 not fabricated; free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted).

## What was verified first-hand (this session)

- `pytest -q -W error tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **41 passed / 0 failed**.
- Broader probe/integration/schema/inventory set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`) → **163 passed / 0 failed**.
- Combined focused run (probe + CIK map + `test_verify_gates_workflow_patch` + `test_runner_import_contract`) → **376 passed / 0 failed**.
- New counters and their `total_*` aggregates are covered by `test_coverage_for_cik_distinguishes_xml_zero_from_text_only` and `test_main_offline_integration_partial_coverage` — no coverage gap.
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201**.
- `python -m ruff check`/`format --check` on the probe + tests → **clean**.
- `pytest -q -W error tests/test_gates_workflow.py` (unpatched baseline at current HEAD `e502dc8`) → **7 failed / 16 passed**, all 7 `gates.yml` content; patch resolves all 7 but is maintainer-gated.
- Re-verified the maintainer patch at current HEAD: `git apply` succeeds; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`; `pytest -q -W error tests/test_gates_workflow.py tests/test_verify_gates_workflow_patch.py` → **26 passed / 0 failed** (7 + 19).
- `git fetch origin main` → `0  0` (local HEAD == origin/main); `git diff 7195a33..HEAD -- src tests scripts run_*.py patches .github/workflows` → empty (only handoff docs drifted).
- (Prior full-suite run, committed tree: 5734 passed / 48 skipped / 0 failed excluding `tests/test_gates_workflow.py`.)

## What remains unresolved

- Maintainer-gated only: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials / web UI outside the checkpoint (clears the 7 `tests/test_gates_workflow.py` assertions); (b) H202 paid/consensus data-source authorization for a new strategy family.

## Do NOT Repeat

- Do not commit anything unless explicitly asked (tree is already clean; the probe diff is committed).
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction).
- Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push; do not re-run the full suite unchanged.

## Precise next task for the next agent

1. Await maintainer-gated items (workflow patch landing or H202 authorization). Do not re-run the full suite unchanged.
2. If workflow patch lands: run `tests/test_gates_workflow.py` → expect 7 passed; full suite with patch → 5741/48/0 expected.
3. If H202 authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
4. Otherwise: preserve the clean tree; no implementation work available this cycle.

(End of file)
