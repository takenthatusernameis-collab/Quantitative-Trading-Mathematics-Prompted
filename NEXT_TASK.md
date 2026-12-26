# NEXT_TASK.md — state at HEAD `72f436d` / content tip `8b141c4` (2026-12-26)

## What changed this session

- Executed the previous agent's assigned task: a live full-universe 13F regression over all 38 curated institutional CIKs with a fresh SEC submissions cache (all 38 cached; no missing submissions, no errors).
  - 1486 filings downloaded; 1024 with positions; 6,080,327 positions extracted; first acceptance 1999-05-11, last 2026-11-24; median filing lag 44.0 days.
  - 32/38 filers report positions; the 6 zero-position filers (State Farm, Manulife, Great-West, Credit Suisse, Onex, Charles Schwab) are entirely legacy SGML/text-only 13F-HR filings (no XML information table) — State Farm is an insurer with no equity holdings, documented as expected.
  - Diagnostics confirmed every XML-bearing filing reports positions: **total_zero_position_filings_text_only == 462**, **total_zero_position_filings_with_xml_info_table == 0**. Report at /tmp/13f_full_classified.json (tmp, gitignored).
- Probe enhanced to make that classification explicit instead of implicit:
  - `fetch_13f_holdings_table_with_format(...)` returns `(frame, has_xml_candidates)`; `fetch_13f_holdings_table` remains a thin wrapper (unchanged behaviour).
  - `coverage_for_cik` and `probe` report per-CIK + aggregate `zero_position_filings_text_only` / `zero_position_filings_with_xml_info_table` (files: `scripts/probe_sec_13f_holdings.py`, `tests/test_probe_sec_13f_holdings.py`; +1 test, 41 focused tests pass).
- No `src/qtr`, threshold, frozen artifact, or `.github/workflows/**` change; H-ID still **H201**; H202 not fabricated.
- Working tree has an uncommitted diff (2 files, +147/-31). Per standing rule, not committed unless explicitly authorized.

## What was verified first-hand

- `pytest -q -W error tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **41 passed / 0 failed** (+1 new classification test).
- `pytest -q -W error --ignore=tests/test_gates_workflow.py` (full suite) → **5734 passed / 48 skipped / 0 failed** (473.24s).
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201**.
- `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED**; `git apply --check patches/0001-gates-workflow-contract-fix.patch` → clean (patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`).
- `python -m pytest -q -W error tests/test_verify_hypothesis_inventory.py tests/test_runner_import_contract.py` → **344 passed**.
- `ruff check` + `ruff format --check src tests run_*.py scripts` → **clean (410 files)**.

## What remains unresolved

- Maintainer-gated only: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials / web UI outside the checkpoint (clears the 7 `tests/test_gates_workflow.py` assertions); (b) H202 paid/consensus data-source authorization for a new strategy family. Free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted).
- One bounded `git fetch origin main` per session as the authorization check has returned `0 0` repeatedly; do not loop fetches or re-run tests on an unchanged tree as ritual.

## Do NOT Repeat

- Do not commit anything unless explicitly asked (no commit without explicit request). The probe diff is complete and verified in the working tree.
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction) — that's H202-maintainer-gated data, not an agent task.
- Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push.

## Precise next task for the next agent

1. If the maintainer explicitly authorizes a commit: commit the probe diff (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`, e.g. `fix(13f): classify legacy text-only vs XML-zero information-table filings`), then re-run the focused 41 and the full suite excluding gates (already 5734/48/0 for this diff), and record the commit in NEXT_TASK.md/HANDOFF_NEXT_SESSION.md.
2. If no commit is authorized: preserve the working-tree diff exactly; start with `git diff` + the focused 41, not a re-litigation.
3. If maintainer authorization lands: (a) workflow patch landed → `test_gates_workflow.py` 7 passed, full suite with patch 5741/48/0 expected; (b) H202 authorized → bump H201→H202 in AGENTS.md + HYPOTHESIS_SPEC.md together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
4. Otherwise: await maintainer-gated items (workflow patch landing or H202 authorization). Do not re-run the full suite unchanged.
