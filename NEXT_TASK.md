# NEXT_TASK.md — state at HEAD `3a9cc8a` (2026-12-26); uncommitted 13F User-Agent fix in working tree

## What changed this session

- HEAD is now the docs-only handoff commit `3a9cc8a` on top of `c6ef1bd` on top of `1a75876`; the committed tree is clean, but the working tree contains an **uncommitted** 13F User-Agent fix (next bullet). `git fetch origin main` → `0  0` at `3a9cc8a`.
- Previous agent's assigned task is DONE: the 13F probe enhancement is committed in `7195a33`, and its tri-state diagnostic fix is committed in `1a75876` (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`, 211 insertions / 46 deletions; empty commit message but substantive, not marker-only).
- `fetch_13f_holdings_table_with_format(...)` now returns `(frame, xml_state)` with `xml_state` in `{"holdings","xml_unusable","text_only","unavailable"}`; `fetch_13f_holdings_table` remains a behaviour-unchanged wrapper. New `zero_position_filings_unavailable` per-CIK counter and `total_zero_position_filings_unavailable` aggregate; existing counts are strictly structural (never conflate a fetch failure with a legacy text-only filing). New tests pin both states at the fetch and coverage levels.
- No source/threshold/frozen-artifact/workflow changes were committed this session; H-ID still **H201**; H202 not fabricated; free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted). The committed baseline is clean (HEAD `3a9cc8a` is docs-only).
- **Uncommitted working-tree fix (not committed):** `fetch_13f_holdings_table_with_format(..., user_agent=...)` accepted a custom User-Agent but silently ignored it. `_http_get` now accepts `user_agent` with a fallback to `qtr.data.insider.user_agent`; `_load_filing_documents` and `fetch_13f_holdings_table_with_format` thread it through the filing-index and information-table requests; docstrings updated. Tests: two new tests (custom UA forwarding; default fallback) and five existing `_http_get` fakes updated to mirror the new signature. Files: `scripts/probe_sec_13f_holdings.py`, `tests/test_probe_sec_13f_holdings.py` (76 insertions / 14 deletions in the script, 60/14 in the test file).

## What was verified first-hand (this session)

- `pytest -q -W error tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **49 passed / 0 failed** (working tree with the uncommitted fix).
- Broader probe/integration/schema/inventory set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`, `test_verify_gates_workflow_patch`, `test_runner_import_contract`) → **547 passed / 0 failed**.
- Full suite (excluding maintainer-gated `tests/test_gates_workflow.py`): **5742 passed / 48 skipped / 0 failed** (8:00; with the uncommitted fix).
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201**.
- `python -m ruff check src tests run_*.py scripts` → **All checks passed**; `ruff format --check` → **410 files already formatted**.
- `git fetch origin main` → `0  0` (local HEAD == origin/main).
- `pytest -q -W error tests/test_gates_workflow.py` (unpatched baseline) → **7 failed / 16 passed**, all 7 `gates.yml` content.
- Patch landing independently verified in a clean temp worktree at HEAD: `git apply patches/0001-gates-workflow-contract-fix.patch` then `pytest -q -W error tests/test_gates_workflow.py tests/test_verify_gates_workflow_patch.py` → **26 passed / 0 failed**; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b` (matches the recorded value). Worktree removed; main tree untouched.
- Re-verified first-hand at `c6ef1bd` (docs-only on top of `1a75876`): focused set → **94 passed / 0 failed**; `git apply --check` on the patch → clean; unpatched `tests/test_gates_workflow.py` → **7 failed / 16 passed**; patched temp worktree → **26 passed / 0 failed** with the same sha256 `62bd6f94…363b`.

## What remains unresolved

- Maintainer-gated only: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials / web UI outside the checkpoint (clears the 7 `tests/test_gates_workflow.py` assertions); (b) H202 paid/consensus data-source authorization for a new strategy family.

## Do NOT Repeat

- Do not re-commit the probe fix (already in `1a75876`); do not commit anything unless explicitly asked.
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction).
- Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push; do not re-run the full suite unchanged.

## Precise next task for the next agent

1. If explicitly authorized, commit the uncommitted 13F User-Agent fix (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`), then re-run the focused set (expect 49 passed) and confirm the full suite excluding `tests/test_gates_workflow.py` (expect 5742/48/0). If not authorized, leave it uncommitted and preserve the working tree; do not commit without explicit authorization.
2. Await maintainer-gated items (workflow patch landing or H202 authorization). Do not re-run the full suite unchanged.
3. If workflow patch lands: run `tests/test_gates_workflow.py` → expect 7 passed; full suite with patch → 5741/48/0 expected. (Patch already verified applyable and sufficient in a temp worktree: 26/26 with the patch-verifier.)
4. If H202 authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
5. Otherwise: do not re-run the full suite unchanged; preserve the uncommitted fix and the clean committed baseline.

(End of file)
