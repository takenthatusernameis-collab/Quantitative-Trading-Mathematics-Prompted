# HANDOFF_NEXT_SESSION.md — 13F probe tri-state fix committed (HEAD `3a9cc8a`); uncommitted 13F User-Agent fix in working tree (2026-12-26)

## State
HEAD `3a9cc8a` (docs-only handoff commit on top of `c6ef1bd` on top of `1a75876`); the committed tree is clean, but the working tree now contains an **uncommitted** 13F User-Agent fix (see addendum). The tri-state probe fix is committed in `1a75876`. H-ID still **H201**; H202 not fabricated; free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted).

## What changed (committed in `1a75876`, building on `7195a33`)
- `scripts/probe_sec_13f_holdings.py` / `tests/test_probe_sec_13f_holdings.py`: fixed a diagnostic defect where network/access failures were misclassified as "text-only" or "XML zero" positions. `fetch_13f_holdings_table_with_format(...)` now returns `(frame, xml_state)` with `xml_state` in `{"holdings","xml_unusable","text_only","unavailable"}`; `fetch_13f_holdings_table` unchanged wrapper. New `zero_position_filings_unavailable` per-CIK counter and `total_zero_position_filings_unavailable` aggregate; existing counts are now strictly structural. New tests pin both states at fetch and coverage levels.

## What was verified first-hand (this session)
- `pytest -q -W error tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **47 passed / 0 failed** (on the committed tree).
- Broader probe/integration/schema/inventory set → **498 passed / 0 failed**.
- Full suite (excluding maintainer-gated `tests/test_gates_workflow.py`): **5734 passed / 48 skipped / 0 failed** (prior agent; tree content since then is only the already-committed probe fix, and focused reruns pass).
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff check`/`format --check` clean on the probe + tests; `git apply --check patches/0001-...patch` clean.
- `tests/test_gates_workflow.py` baseline (unpatched): **7 failed / 16 passed**, all `gates.yml` content.
- Patch landing verified independently in a clean temp worktree at HEAD: apply `patches/0001-gates-workflow-contract-fix.patch` → `pytest -q -W error tests/test_gates_workflow.py tests/test_verify_gates_workflow_patch.py` → **26 passed / 0 failed** (7 workflow assertions + 19 patch-verifier assertions); patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b` (matches the value recorded in the handoff). Worktree removed afterward; main tree untouched.

## Remaining blockers (maintainer-gated only)
- Landing `patches/0001-gates-workflow-contract-fix.patch` (patched `gates.yml` sha256 `62bd6f94...363b`) → clears 7 workflow assertions. Patch verified applyable and sufficient; only the maintainer workflow-write permission / controller restore blocks landing it.
- H202 paid/consensus data-source authorization.

## Do NOT Repeat
- Do not re-commit the probe fix (already in `1a75876`); do not commit unless explicitly asked. Do not loop `git fetch`. Do not run another cross-section; do not re-run the full suite unchanged; do not retry the blocked workflows push.

## Precise next task
Await maintainer-gated items (workflow patch landing → run `test_gates_workflow.py` and expect 7 passed, then full suite with patch → expect 5741/48/0; H202 authorized → bump H201→H202 + open family per `NEW_FAMILY_RESEARCH_REGISTER.md`). Otherwise: preserve clean tree, no implementation work this cycle.

(End of file)

## Cycle 1105 Addendum (2026-12-26 — 13F custom User-Agent fix, uncommitted; HEAD `3a9cc8a`)

- **Assigned prior task verified complete:** the tri-state 13F probe fix is committed in `1a75876`; do not re-commit it.
- **New defect found and fixed in the working tree (uncommitted):** `fetch_13f_holdings_table_with_format(..., user_agent=...)` accepted a custom User-Agent but silently ignored it. `_http_get` now accepts `user_agent` and falls back to `qtr.data.insider.user_agent`; `_load_filing_documents` and `fetch_13f_holdings_table_with_format` thread it through the filing-index and information-table requests; docstrings updated. `tests/test_probe_sec_13f_holdings.py` gains two tests (custom UA forwarding; default fallback) and the five existing `_http_get` fakes now mirror the new signature.
- **Verified first-hand:** focused `tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **49 passed / 0 failed**; broader probe/integration/schema/inventory set (incl. `test_runner_import_contract`) → **547 passed / 0 failed**; full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5742 passed / 48 skipped / 0 failed** (8:00); `ruff check`/`format --check` clean on changed files and repo-wide (410 files); inventory IN SYNC H201; `tests/test_gates_workflow.py` baseline still **7 failed / 16 passed**, the same 7 maintainer-gated contract assertions.
- **Uncommitted:** the code/test fix is in the working tree only; HEAD is `3a9cc8a` (docs-only on `c6ef1bd`). The next agent should commit it only if explicitly authorized, then re-run the focused set. No commit was made (no explicit authorization; the prior handoff says do not commit unless asked).
- **Unchanged blockers:** workflow patch landing (maintainer token lacks `workflows` scope) and H202 paid-source authorization.
