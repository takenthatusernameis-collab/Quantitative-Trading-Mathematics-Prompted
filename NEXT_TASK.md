# NEXT_TASK.md — state at HEAD `070904a` (2026-12-26; == `origin/main`; harness docs commit on code HEAD `4b0b003`); the 13F probe / CIK map / CIK cache / throttle-retry assignment is complete and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`); the gates patch is maintainer-gated (live sha `0ecc409b…`, not landed); Cycle 1122 added the read-only H199 coverage diagnostic + 4 tests, and Cycle 1124 adds the runner's `--frames`/`--require-coverage` guard + 7 tests (uncommitted source/test changes; corrected re-run not authorized/performed)

## Cycle 1118 (2026-12-26) — fresh verification at HEAD `b82bda2`; no new assignment, no source change, maintainer-gated items unchanged

- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `b82bda2`); `b82bda2` is the harness docs-only commit on top of code HEAD `51a9314` (touches only `HANDOFF_NEXT_SESSION.md` / `NEXT_TASK.md`; source content identical to `51a9314`/`4b0b003`). Working tree clean (`git status --short` empty).
- The prior assignment (13F probe / tri-state / custom-User-Agent / full-38 regression + throttle-retry / BlackRock CIK map / CIK cache) is COMPLETE and committed. No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- Fresh first-hand at `b82bda2`:
  - focused 13F + CIK-map → **55 passed / 0 failed** (0.77s).
  - broader probe/schema/inventory/contract set (`-k "probe or schema or inventory or contract or gates_patch"`) → **1305 passed / 1 skipped / 0 failed** (68.27s; the skip is the known `test_causality_invariant.py:269` constant-position test).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `verify_gates_workflow_patch.py` (live unpatched) → **PATCH VERIFIED**, 0 violations; live `gates.yml` sha256 still `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` → patch NOT landed; unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed** (all `gates.yml` content).
  - Patched end-to-end in a temp worktree at `b82bda2` → **26 passed / 0 failed** (0.37s); patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`. Worktree removed; main tree untouched.
  - CIK cache `.cache/13f/institutional_ciks.json` → 38 entries, no `0001003283`, has `0002012383` (clean).
  - `ruff check` / `ruff format --check` on `src tests run_*.py scripts` → clean (410 files already formatted).
  - Patched-CI job re-confirmed: `python scripts/backtest_perf_regression_gate.py` → exit 0, `PERF GATE: 100 symbols x 252 bars -> 0.422s (limit 5s), 10.7MB peak, 13668 trades`, so the workflow step added by the patch passes on its own.
- No commit made (standing rule: commit only when the maintainer explicitly asks); the handoff documents are the only edits (uncommitted).

## Precise next task for the next agent (Cycle 1118)

1. If the workflow patch lands (live `gates.yml` sha256 becomes `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite and record actual counts (expected **5755 passed / 48 skipped / 0 failed**).
2. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
3. Otherwise: preserve the clean tree, start with `git status`/`git diff` and the focused 55, and await maintainer action. Do not re-run the full suite unchanged, re-probe exhausted sources, re-add the cache extras merge, revert the CIK map fix, or invent a family. Do not change the CIK map further without maintainer direction.

## Cycle 1117 (2026-12-26) — fresh verification at HEAD `86547af`; gates patch proven sufficient on the full suite

- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `86547af`); `86547af` is the harness docs-only commit on top of code HEAD `4b0b003` (touches only `HANDOFF_NEXT_SESSION.md` / `NEXT_TASK.md`). Working tree clean before this handoff edit.
- The prior assignment (13F probe / CIK map / CIK cache / throttle-retry) is complete and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`). No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- Fresh first-hand at `86547af`:
  - focused 13F + CIK-map (`tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py`) → **55 passed / 0 failed** (0.82s).
  - broader probe/schema/inventory/contract set → **498 passed / 0 failed** (2.32s).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201** (recorded high-water 201, README H201).
  - `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations; patch applies clean; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`.
  - live (unpatched) `gates.yml` sha256 still `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` → patch NOT landed (maintainer-gated; unpatched `tests/test_gates_workflow.py` still 7 failed / 0 passed).
  - CIK cache `.cache/13f/institutional_ciks.json` → 38 entries, no `0001003283`, has `0002012383` (clean).
  - `git status --short` clean before this edit; `git rev-parse HEAD origin/main` → both `86547af`.
- NEW end-to-end verification: in a temp copy of the tree (`/tmp/verify_patch_repo`, removed after the run) with `patches/0001-gates-workflow-contract-fix.patch` applied, the **full suite** `python -m pytest -q -W error` → **5755 passed / 48 skipped / 0 failed** (557.45s / 9:17). This is the `4b0b003` baseline 5748/48 plus the 7 gates assertions now passing; it proves the patch is sufficient project-wide, not only on the two focused files. If the maintainer lands the patch, the main-tree full suite should reproduce 5755/48/0.
- No commit made (standing rule: commit only when the maintainer explicitly asks); the handoff documents are the only edits (uncommitted).

## Cycle 1115 (2026-12-26) — CIK map fix landed in `46b5965` and verified

- HEAD == `origin/main` == `46b5965` (2026-12-26T16:02:46Z); clean tree before this handoff edit. Commit `46b5965` (empty harness message) contains the Cycle 1114 CIK-map fix: `scripts/probe_sec_13f_holdings.py` replaces `"0001003283": "BlackRock Inc"` with `"0002012383": "BlackRock Inc"` and adds `test_blackrock_cik_maps_to_current_filer` asserting 2012383 is mapped and 1003283 is absent. It is substantive (8 insertions / 1 deletion), not a control-marker commit. Do NOT re-commit or re-litigate it.
- Focused 13F + CIK-map (`tests/test_probe_sec_13f_holdings.py` + `tests/test_rebuild_13f_cik_map.py`) → **54 passed / 0 failed** (0.93s): the 53 baseline plus the new BlackRock regression test.
- Broader probe/schema/inventory/contract set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`, `test_verify_gates_workflow_patch`, `test_runner_import_contract`) → **498 passed / 0 failed**.
- Full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5747 passed / 48 skipped / 0 failed** (9:15; +1 vs the 5746 baseline for the new test).
- Live spot check (fresh temp cache): `probe(["0002012383"])` → 4 filings (2025-12-31, 2026-03-31, 2026-06-30, 2026-09-30), 201,746 positions, last acceptance 2026-11-13, last report 2026-09-30. `0001003283` is absent from `INSTITUTIONAL_CIKS` and `UNIQUE_CIKS`.
- `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff check` / `ruff format --check` on both changed files → clean.
- Unpatched `tests/test_gates_workflow.py` → still **7 failed / 0 passed** (maintainer-gated `gates.yml` content; live sha `0ecc409b…`); `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations; `git apply --check` clean.
- No commit was made by this session (standing rule: commit only when the maintainer explicitly asks). The handoff documents are the only edits (uncommitted).

## Cycle 1116 (2026-12-26) — CIK-cache fix committed in `4b0b003`

- The residual data-integrity defect from Cycle 1115 is fixed: `load_cik_name_map` now returns exactly `INSTITUTIONAL_CIKS` and rewrites the gitignored cache when it differs, so the stale CIK `0001003283` (BlackRock Group LTD) cannot be resurrected.
- Committed in `4b0b003` (harness auto-commit; 2 files / 21 insertions, 10 deletions) along with `tests/test_probe_sec_13f_holdings.py::test_load_cik_name_map_drops_cik_removed_from_universe`.
- Verified first-hand at `4b0b003`: focused 13F + CIK-map → **55 passed / 0 failed**; broader probe/schema/inventory/contract set → **498 passed / 0 failed**; full suite excluding `tests/test_gates_workflow.py` → **5748 passed / 48 skipped / 0 failed** (9:11); `ruff check` / `ruff format --check` on both changed files → clean; tree clean and == `origin/main`.

## What changed this session

- Previous agent's assigned task is DONE: the 13F probe enhancement is committed in `7195a33`, and its tri-state diagnostic fix is committed in `1a75876` (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`, 211 insertions / 46 deletions; empty commit message but substantive, not marker-only).
- Cycle 1105: the 13F custom User-Agent forwarding defect is now FIXED AND COMMITTED in `9410b06` (HEAD, == `origin/main`), together with handoff updates. `fetch_13f_holdings_table_with_format(..., user_agent=...)` now threads a custom User-Agent through `_http_get` (falling back to `qtr.data.insider.user_agent`), `_load_filing_documents`, and the information-table requests; docstrings updated. Two new tests (custom UA forwarding, default fallback) and five `_http_get` fakes updated. This commit was pushed by the harness with an empty commit message; its content is correct, but the handoff text inside it still described the fix as "uncommitted" — that is corrected by this handoff.
- No source/threshold/frozen-artifact/workflow changes this cycle beyond that fix; H-ID still **H201**; H202 not fabricated; free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted).
- Cycle 1106: prior assignment re-verified complete at committed HEAD `75fcf4c` (harness docs-only commit on top of `9410b06`; source == `9410b06`). Fresh checks: gates unpatched **7 failed / 0 passed** (the "16 passed" figure was stale; corrected in Cycle 1108); 13F + CIK-map **49 passed**; broader probe/schema/inventory set **498 passed**; inventory **IN SYNC H201**; patch verifier **PATCH VERIFIED**; ruff clean (410 files); tree clean and == `origin/main`. No non-gated implementation work remains; only these handoff documents were edited (docs-only, uncommitted).
- Cycle 1112: executed the prior agent's outstanding full-38-CIK 13F verification task and fixed a real rate-limit blocker. Full live regression: **38/38 CIKs, 0 missing submissions/errors, 1,486 filings, 1,024 filings with positions, 6,080,327 positions extracted, 462 zero-position filings — 462 text-only, 0 `xml_unusable`, 0 `unavailable`**; **no current filer (last report >= 2024-01-01) has zero positions**. Six zero-position CIKs are historical/non-equity (State Farm, Manulife, Great-West, Credit Suisse, Onex, Charles Schwab). Artifact: gitignored `.cache/13f_full38_20261226_144003/` (`coverage.json` + `batch_1..5.json` + `verification.md`); kept out of the audited `.experiments/nf_runs` inventory (131 dirs).
- Defect found: the first full attempt hit SEC HTTP 429 after ~196 filings and marked 192/196 filings `unavailable` (false regression). `scripts/probe_sec_13f_holdings.py::_http_get` now throttles to 0.12s (~8.3 req/s, under EDGAR's 10/s) and retries 429/500/502/503/504 up to 3x with exponential backoff or numeric `Retry-After`; other errors propagate. Added 4 tests (429 retry, 404 no-retry, bounded-exhaustion, request spacing). Focused **53 passed / 0 failed** (was 49); broader probe/schema/inventory/contract set **551 passed / 0 failed**; ruff clean on both changed files. No `src/qtr`, threshold, frozen artifact, workflow, or gate change.
- CIK-map caveat: `0001003283` resolves to **BlackRock Group LTD**, not "BlackRock Inc"; its last 13F-HR is 2017-02-10 (report 2016-12-31) and it files `13F-NT` (excluded). The map label is stale; the current BlackRock 13F filer may be a different CIK. The parser is not at fault (16 filings/198,686 positions through 2016). Review with the maintainer if a current BlackRock cross-section is required.
- No commit was made by this session (standing rule: commit only when the maintainer explicitly asks). Working tree has only the two handoff documents modified (these edits, uncommitted). The script/test diff + artifact + the earlier handoff docs were committed by the harness auto-commit in `e02f43e`.

## Cycle 1113 (2026-12-26) — verified at committed HEAD `e02f43e` (== `origin/main`), clean tree

- The prior assignment is COMPLETE and committed: `e02f43e` (2026-12-26T15:00:54Z) contains the full-38-CIK 13F regression evidence (in `.cache/13f_full38_20261226_144003/`, gitignored, kept out of the audited `.experiments/nf_runs` inventory) and the real rate-limit fix: `scripts/probe_sec_13f_holdings.py` +65/-12 (`_EDGAR_MIN_REQUEST_INTERVAL = 0.12`, `_EDGAR_MAX_RETRIES = 3`, retry on 429/500/502/503/504 with numeric `Retry-After` or bounded backoff, other errors propagate) and `tests/test_probe_sec_13f_holdings.py` +113 (4 new tests: 429 retry, 404 no-retry, bounded exhaustion, request spacing). The commit message is empty (harness auto-commit); the content is substantive and verified — do NOT re-commit or re-litigate it.
- Fresh first-hand at `e02f43e` (clean tree before this handoff edit):
  - focused 13F + CIK-map → **53 passed / 0 failed** (0.76s).
  - broader probe/schema/inventory/contract set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`, `test_verify_gates_workflow_patch`, `test_runner_import_contract`) → **498 passed / 0 failed**; 498 + 53 focused = the previously recorded 551.
  - full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5746 passed / 48 skipped / 0 failed** (9:16).
  - unpatched `tests/test_gates_workflow.py` alone → **7 failed / 0 passed** (7 tests, all `gates.yml` content; live sha `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9`).
  - `patches/0001-gates-workflow-contract-fix.patch` → `git apply --check` clean; `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations; patched sha `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b` (maintainer must land with workflows-scoped credentials).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff check` / `ruff format --check` on the two changed files → clean.
- No source, threshold, frozen-artifact, workflow, or gate change this session; no marker/control commit counted as progress. The only edits are these handoff documents (uncommitted by the no-commit rule).

## What remains unresolved

- The full-38 13F rate-limit fix, its 4 tests, and the new artifact are **committed** in `e02f43e` (empty message, harness auto-commit). The artifact lives in gitignored `.cache/13f_full38_20261226_144003/` so the audited `.experiments/nf_runs` inventory stays at 131 dirs; full suite excluding the maintainer-gated `tests/test_gates_workflow.py` → **5747 passed / 48 skipped / 0 failed** (Cycle 1115 re-verification, includes the new BlackRock test).
- Maintainer-gated only: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials / web UI outside the checkpoint (clears the 7 `tests/test_gates_workflow.py` assertions); (b) H202 paid/consensus data-source authorization for a new strategy family.
- The CIK-map `0001003283` → `0002012383` fix is **committed and verified** in `46b5965` (Cycle 1115); the current BlackRock, Inc. 13F filer resolves correctly and the historical Group LTD entity is out of the curated universe. The CIK-cache fix (`load_cik_name_map` returns exactly `INSTITUTIONAL_CIKS`, drops stale `0001003283`, rewrites cache when it differs) is **committed and verified** in `4b0b003` (Cycle 1116); the gitignored `.cache/13f/institutional_ciks.json` no longer carries `0001003283` and removed CIKs cannot be resurrected. The default probe iterates `UNIQUE_CIKS` and never fetches removed CIKs. Do not change the CIK map further without maintainer direction.
- Note: `e02f43e` and `46b5965` (like `9410b06`) have empty commit messages from harness auto-commits; their content is correct and verified. The stale "uncommitted" handoff text is superseded by this file.

## Do NOT Repeat

- Do not re-commit the tri-state fix (`1a75876`), the User-Agent fix (`9410b06`), the throttle/retry fix (`e02f43e`), or the CIK map fix (`46b5965`); all are committed/pushed. Re-running the full 38-CIK probe without the throttle/retry hits HTTP 429 after ~196 filings and marks most filings `unavailable` (false regression).
- Do not revert the CIK map change (`46b5965`) or remove `test_blackrock_cik_maps_to_current_filer`; do not re-run the full suite unchanged (baseline excluding `tests/test_gates_workflow.py` is now 5747 passed / 48 skipped / 0 failed).
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction). Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push.

## Precise next task for the next agent

1. Do NOT re-commit the CIK map fix (`46b5965`, 1 line + 7 test lines), the CIK-cache fix (`4b0b003`, 2 files / 21 insertions, 10 deletions), or the throttle/retry fix (`e02f43e`); all are committed/pushed. A follow-up commit only to add a message is optional, not required for correctness, and is not counted as progress. The working tree is clean and == `origin/main` at `86547af` (docs-only on top of code HEAD `4b0b003`).
2. If the workflow patch lands (live `gates.yml` sha256 becomes `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`) → run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) together with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite and record actual counts. The full suite with the patch was already verified end-to-end in a temp copy at `86547af` → **5755 passed / 48 skipped / 0 failed** (9:17); the main-tree run after landing should reproduce that exactly. Baseline excluding `tests/test_gates_workflow.py`: **5748 passed / 48 skipped / 0 failed**.
3. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
4. Otherwise: preserve the clean tree, start with `git status`/`git diff` (should be clean before handoff edits) and the focused 55, and await maintainer action — do not re-run the full suite unchanged (the patched full-suite result is recorded), re-probe exhausted sources, re-add the cache extras merge, or revert the CIK map fix. Do not change the CIK map further without maintainer direction; the source map is fixed and verified, and the gitignored CIK cache is clean (38 entries, no `0001003283`).

## Cycle 1114 (2026-12-26) — prior assignment complete; CIK data defect fixed in `46b5965`

- Prior assignment (full-38-CIK 13F regression + EDGAR throttle/retry fix) is complete and committed in `e02f43e` (empty harness message, substantive content). Do NOT re-commit or re-litigate.
- Fresh first-hand at `e02f43e` == `origin/main`, clean tree before this edit:
  - focused 13F + CIK-map → **53 passed / 0 failed**; broader probe/schema/inventory/contract set → **498 passed / 0 failed** (498 + 53 = 551).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff` clean on the two changed files; tree clean before this edit.
  - No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- NEW, HARD-EVIDENCED data defect (read-only investigation; fix applied in `46b5965`): `scripts/probe_sec_13f_holdings.py:107` mapped `"0001003283": "BlackRock Inc"`, but 0001003283 is **BlackRock Group LTD** (last 13F-HR **2000-01-26**, 79 filings, no later pages). The current BlackRock, Inc. 13F filer is **0002012383** ("BlackRock, Inc.", ticker BLK), latest 13F-HR **2026-11-13**. The old map dropped BlackRock's recent 13F positions from any cross-section. This supersedes the prior handoff's "2017-02-10" (wrong; live data shows 2000-01-26).
- Status as of 2026-12-26T16:02:46Z: the fix was **APPLIED** by harness commit `46b5965` (see Cycle 1115) and verified. The "NOT applied" posture below is the pre-apply record.
- Why not applied (pre-apply): prior handoff explicitly deferred the map change ("do not change the map without maintainer direction"), and the free-data equity/fund cross-section program is CLOSED (H1–H201), so no current cross-section requires it. The exact fix was prepared for the next agent/maintainer if authorized.
- Pre-apply precise next task (superseded by Cycle 1115): if authorized, change the map to `"0002012383": "BlackRock Inc"` (or add 2012383 and let it win) and add a static-fixture regression test (2012383 = "BlackRock, Inc." with recent 13F; 0001003283 must not be treated as the current filer). Rerun focused 53 / broader 498 / inventory; commit only on explicit instruction. If not authorized, do not change the map; record the defect durably only. Do not guess a CIK — the evidence-backed value is 0002012383.

## Cycle 1119 (2026-12-26) — verified at committed HEAD `b0e94de` (== `origin/main`), clean tree

- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `b0e94de`). Working tree clean (`git status --short` empty).
- The prior assignment (13F probe / CIK map / CIK cache / throttle-retry) is COMPLETE and committed. No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- Fresh first-hand at `b0e94de`:
  - focused 13F + CIK-map → **55 passed / 0 failed** (1.01s).
  - broader probe/schema/inventory/contract set (`-k "probe or schema or inventory or contract or gates_patch"`) → **1305 passed / 1 skipped / 0 failed** (71.76s; the skip is the known `test_causality_invariant.py:269` constant-position test).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `verify_gates_workflow_patch.py` (live unpatched) → **PATCH VERIFIED**, 0 violations; live `gates.yml` sha256 still `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` → patch NOT landed; unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed** (all `gates.yml` content).
  - CIK cache `.cache/13f/institutional_ciks.json` → 38 entries, no `0001003283`, has `0002012383` (clean).
  - `ruff check` / `ruff format --check` on `src tests run_*.py scripts` → clean (410 files already formatted).
- No commit made (standing rule: commit only when the maintainer explicitly asks); this handoff edit is the only edit (uncommitted).

## Cycle 1120 (2026-12-26) — fresh verification at committed HEAD `f537a48` (== `origin/main`); no new assignment, no maintainer commit, no source change

- HEAD == `origin/main` == `f537a48` (2026-12-26T18:18:07Z; docs-only, adds the Cycle 1119 block to `NEXT_TASK.md`; code HEAD `4b0b003`). Working tree clean before this handoff edit. The file header previously said `b82bda2`; corrected here to `f537a48`.
- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date). The prior assignment (13F probe / tri-state / custom-User-Agent / full-38 regression + throttle-retry / BlackRock CIK map / CIK cache) is COMPLETE and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`).
- Fresh first-hand at `f537a48`:
  - focused 13F + CIK-map → **55 passed / 0 failed** (0.81s).
  - patched gates + patch-verifier in a temp worktree (patch applied; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`) → **26 passed / 0 failed** (0.40s).
  - unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed** (7 tests, all `gates.yml` content); live sha still `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` → patch NOT landed (maintainer-gated).
  - broader probe/schema/inventory/contract set (`-k "probe or schema or inventory or contract or gates_patch"`) → **1305 passed / 1 skipped / 0 failed** (68.86s; the skip is the known `tests/test_causality_invariant.py:269` constant-position test).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; CIK cache `.cache/13f/institutional_ciks.json` → 38 entries, no `0001003283`, has `0002012383`.
  - `ruff check` / `ruff format --check` → clean (410 files).
- Full-suite figures recorded, NOT re-run (do-not-repeat rule): unpatched excluding `tests/test_gates_workflow.py` → **5748 passed / 48 skipped / 0 failed** at `4b0b003`; patched full suite in a temp copy at `86547af` → **5755 passed / 48 skipped / 0 failed** (557.45s). `f537a48` adds only docs, so both transfer. The temp worktree used for the patched focused check was removed; main tree untouched.
- No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress. No commit made (standing rule: commit only when the maintainer explicitly asks); this handoff edit is the only uncommitted change.

## Prior-cycle records (for context)

### Cycle 1109 (2026-12-26) — re-verified at committed HEAD `1285601` (== `origin/main`)

- No new assignment landed; no maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `1285601`). Source tree clean; HEAD docs-only commits touch only `HANDOFF_NEXT_SESSION.md` and `NEXT_TASK.md`.
- Fresh first-hand re-verification: `git rev-parse HEAD origin/main` → both `1285601f0544096ff33b26226217d7d6269e9a6b`; `sha256sum .github/workflows/gates.yml` → `0ecc409b…` (unpatched, unchanged); unpatched `pytest -q -W error tests/test_gates_workflow.py` → **7 failed / 0 passed**; `verify_gates_workflow_patch.py` → **PATCH VERIFIED** (live blob a8126b8, patched sha `62bd6f94…`); maintainer must land with workflows-scoped credentials.
- No implementation work was possible this cycle without maintainer action.

### Cycle 1108 (2026-12-26) — re-verified at committed HEAD `eac5744` (docs-only commit on top of `2419a9f`)

- No new assignment landed and no maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `eac5744`). Source tree clean; `eac5744` touches only `HANDOFF_NEXT_SESSION.md` and `NEXT_TASK.md`.
- Fresh first-hand: focused 13F + CIK-map → **49 passed**; broader probe/schema/inventory/contract set → **498 passed**; patched gates + patch-verifier in a temp worktree → **26 passed**; unpatched `test_gates_workflow.py` alone → **7 failed / 0 passed** (7 tests); unpatched combined with the 19-test verifier → **7 failed / 19 passed**; patch applies clean (10 insertions / 2 deletions); live sha `0ecc409b…`; patched sha `62bd6f94…`; inventory **IN SYNC H201**; ruff clean (410 files); `git rev-parse HEAD origin/main` → both `eac5744`.
- **Correction to prior handoff counts:** the "7 failed / 16 passed" and "expect 23 passed" figures were stale/incorrect. `tests/test_gates_workflow.py` has 7 tests (all failing on `gates.yml` content); `test_verify_gates_workflow_patch.py` has 19. The only failures are the maintainer-gated `gates.yml` content.
- Housekeeping: pruned two stray detached temp worktrees and a stale worktree lock; three pre-existing `/tmp` verification worktrees from earlier sessions remain registered but are outside the repo and harmless. No source, runner, gate, threshold, or frozen-artifact changes; no marker/control commit counted as progress.

## Cycle 1121 (2026-12-26) — fresh verification at committed HEAD `c17820d` (== `origin/main`); no new assignment, no source change

- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `c17820d`). `c17820d` is a harness docs-only commit on top of code HEAD `4b0b003`. Working tree clean (`git status --short` empty).
- The prior assignment (13F probe / tri-state / custom-User-Agent / full-38 regression + throttle-retry / BlackRock CIK map / CIK cache) is COMPLETE and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`). No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- Fresh first-hand at `c17820d`:
  - focused 13F + CIK-map → **55 passed / 0 failed** (0.81s).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `verify_gates_workflow_patch.py` (live unpatched) → **PATCH VERIFIED**, 0 violations; live `gates.yml` sha256 still `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` → patch NOT landed (maintainer-gated); unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed** (all `gates.yml` content).
  - CIK cache `.cache/13f/institutional_ciks.json` → 38 entries, no `0001003283`, has `0002012383` (clean).
  - `ruff check` / `ruff format --check` on `src tests run_*.py scripts` → clean (410 files already formatted).
- No commit made (standing rule: commit only when the maintainer explicitly asks); this handoff edit is the only uncommitted change.

## Precise next task for the next agent (Cycle 1121)

1. If the workflow patch lands (live `gates.yml` sha256 becomes `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite and record actual counts (expected **5755 passed / 48 skipped / 0 failed**, matching the temp-copy proof at `86547af`).
2. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
3. Otherwise: preserve the clean tree, start with `git status`/`git diff` and the focused 55, and await maintainer action. Do not re-run the full suite unchanged (the patched full-suite result is recorded), re-probe exhausted sources, re-add the cache extras merge, revert the CIK map fix, or invent a family. Do not change the CIK map further without maintainer direction; the source map is fixed and verified and the gitignored cache is clean (38 entries, no `0001003283`).

## Cycle 1122 (2026-12-26) — new evidence defect found: the committed H199 artifact is coverage-invalid, not a clean walk-forward REJECT

- No maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `4deec4b`, a harness docs commit on code HEAD `4b0b003`). The prior 13F/CIK assignment is complete and committed; nothing to re-litigate.
- New task executed: a read-only freshness/coverage audit of the most recent NF runs (H199/H200/H201). H200/H201 match their registered verdicts (H200 OOS −1.1668, 2/8, IR −1.0926, p=0.0140 but IR<0; H201 OOS +0.8125, 4/8, p=0.9143, IR −0.0478). H199 does **not** match a clean walk-forward: its runner calls `shares_probe.frame_periods(12)` (`run_nf_20261122_04_size_premium.py:565`), i.e. the 12 most recent completed quarters CY2023Q4–CY2026Q3. With `PIT_LAG_DAYS=90`, the first usable shares refresh is **2024-03-31**, while the pre-registered train ends **2021-12-31** and val ends **2023-12-31**. Both windows therefore contain **zero** market-cap observations.
- H199 committed artifact evidence (`.experiments/nf_runs/nf_20261122_04_size_premium_20261123_004459/summary.json` + `grid.csv`): all four `wf_train_sharpe` values are `0.0`; `selected` is the first grid row `{n_bins:3, vol_target:0.1}` (not a walk-forward choice); `wf_train_sharpe`/`train_selected_sharpe` are `0.0`; `val` is entirely flat (Sharpe/PF/maxDD/total_return `0.0`, trades `0`, periods `520`); `test` (2024–2026) has data (Sharpe `0.6878`, PF `1.1307`, 689 trades); `oos_val_test` Sharpe `0.5291` is the zero-val + active-test mixture. The reported OOS `0.529` and REJECT `3/8` are therefore **not a validated walk-forward result**; the size premium remains untested on a valid train/val/OOS split.
- What changed (durable, additive; `src/qtr`, the runner, gates, thresholds, frozen numbers, and the H199 artifact are **unchanged**): new `scripts/diagnose_h199_feature_coverage.py` (pure coverage/degeneracy assessment + `--json`/`--strict`; read-only, never modifies artifacts) and `tests/test_diagnose_h199_feature_coverage.py` (4 tests: `frame_periods` parity with the probe, the committed H199 artifact is flagged coverage-invalid/selection-degenerate/val-flat/walk-forward-invalid, a 52-quarter full-history control covers train/val, and the diagnostic is read-only). `--strict` exits 1 on the current H199 artifact, so a future run can fail loudly instead of publishing a degenerate selection.
- Verification this session:
  - `pytest -q -W error tests/test_diagnose_h199_feature_coverage.py tests/test_nf_20261122_04_size_premium.py` → **27 passed / 0 failed** (1.07s).
  - broader probe/schema/inventory/contract set (`-k "probe or schema or inventory or contract or gates_patch"`) → **1306 passed / 1 skipped / 0 failed** (65.86s); the skip is the known `test_causality_invariant.py:269` constant-position test.
  - full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5752 passed / 48 skipped / 0 failed** (481.26s / 8:01) at the new tree (baseline 5748 + 4 new tests).
  - `python scripts/diagnose_h199_feature_coverage.py` → exit 0 with the report; `--strict` → exit 1 (`walk_forward_invalid: true`).
  - `ruff check` / `ruff format --check` on both new files → clean; `verify_hypothesis_inventory.py` → **IN SYNC H201** (no H-ID change; no new hypothesis fabricated).
  - unpatched `tests/test_gates_workflow.py` → still **7 failed / 0 passed** (maintainer-gated `gates.yml` content; live sha `0ecc409b…` unchanged); `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations.
- What remains unresolved:
  - H199's corrected re-run is **NOT authorized/performed**. The committed REJECT should be labeled "coverage-invalid / not a clean walk-forward", not used as evidence against the size premium. A full-history re-run needs ~52 SEC frame quarters (CY2013Q4–CY2026Q3; ~52 requests) to cover the 2015-01-01 start with the 90-day lag, plus a coverage guard that fails unless train and val are covered; the result must be recorded under a new H-ID or an explicit H199-correction amendment, with `HYPOTHESIS_SPEC.md`/`AGENTS.md`/register updated together per the maintainer's convention.
  - Maintainer-gated workflow patch still not landed (live gates sha unchanged); H202 paid/consensus authorization still absent.
- Do NOT Repeat: do not re-run H199 with the 12-quarter window or treat the committed artifact as a clean walk-forward; do not modify the frozen H199 artifact/verdict to "fix" the zero grid; do not fabricate H202 or a new equity cross-section; do not edit `.github/workflows/**` in a commit; do not re-run the full suite unchanged again (the 5752/48/0 result is recorded); do not re-probe exhausted sources or revert the CIK map fix.
- Precise next task for the next agent:
  1. If the maintainer authorizes a corrected H199 re-run: extend the runner's frame fetch from 12 to 52 quarters (CY2013Q4–CY2026Q3) and add a coverage guard that raises/errors unless the first usable refresh <= train_end and <= val_end; re-execute on the cached price panel + fresh SEC frames; record the new artifact/summary under a new H-ID or an explicit H199-correction amendment, and update `HYPOTHESIS_SPEC.md`, `AGENTS.md`, and the register together. Verify with the new diagnostic (should report `walk_forward_invalid: false`), the H199 test file, and the full suite excluding the gated workflow test.
  2. If the workflow patch lands (live gates sha256 becomes `62bd6f94…363b`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite and record actual counts (expected **5755/48/0**).
  3. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per the register.
  4. Otherwise: preserve the tree, run the focused 27 (new + H199) and the diagnostic, and await maintainer action. Do not re-run the full suite unchanged, re-probe exhausted sources, re-add the CIK cache extras merge, revert the CIK map fix, or invent a family.

## Cycle 1123 (2026-12-26) — verified at committed HEAD `9d84360` (== `origin/main`); clean tree; no conditional trigger fired

- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `9d84360`). `9d84360` is the Cycle 1122 commit that added `scripts/diagnose_h199_feature_coverage.py` + `tests/test_diagnose_h199_feature_coverage.py` and updated `HANDOFF_NEXT_SESSION.md` / `NEW_FAMILY_RESEARCH_REGISTER.md` / `NEXT_TASK.md`. Working tree clean (`git status --short` empty).
- The prior assignment (13F probe / CIK map / cache / throttle-retry + H199 coverage diagnostic) is COMPLETE and committed. No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress. No H-ID fabricated (still H201).
- Fresh first-hand at `9d84360`:
  - focused 27 (`tests/test_diagnose_h199_feature_coverage.py` + `tests/test_nf_20261122_04_size_premium.py`) → **27 passed / 0 failed** (0.82s).
  - `python scripts/diagnose_h199_feature_coverage.py` → exit 0 (report emitted); `--strict` → exit 1 (`walk_forward_invalid: true`), so the committed H199 artifact remains flagged coverage-invalid / not a clean walk-forward.
  - `ruff check` / `ruff format --check` on both diagnostic files → clean.
  - unpatched `tests/test_gates_workflow.py` → still **7 failed / 0 passed** (maintainer-gated `gates.yml` content; live sha `0ecc409b…` unchanged); `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations; patch NOT landed.
  - H202 paid/consensus authorization still absent; corrected H199 re-run NOT authorized.
- No commit made (standing rule: commit only when the maintainer explicitly asks); this handoff edit is the only uncommitted change.

## Cycle 1124 (2026-12-26) — enabled the guarded H199 full-history re-run (not executed); no maintainer trigger fired

- Starting state: HEAD == `origin/main` == `070904a` (harness docs commit on code HEAD `4b0b003`); clean tree before this session's edits. No new maintainer assignment/commit arrived (`git fetch origin main` up to date; live gates sha still `0ecc409b…` → patch NOT landed; H202 paid/consensus authorization absent; corrected H199 re-run NOT authorized). The prior 13F/CIK assignment is complete and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`).
- New task executed: implement the enablement the Cycle 1122/1123 next task called for, WITHOUT executing the corrected re-run or touching the frozen artifact. `run_nf_20261122_04_size_premium.py` now supports `--frames N` (default 12, historical) and `--require-coverage`; any non-default frame count or an explicit coverage request anchors the SEC window to the fixed sample end `END=2026-11-21` and runs `scripts/diagnose_h199_feature_coverage.py::assess_coverage` as a preflight guard that raises `RuntimeError` unless the first PIT-usable refresh (90-day lag) is on/before both `TRAIN_END=2021-12-31` and `VAL_END=2023-12-31`. The default 12/today-anchored path and its output are preserved; a guarded run records `data_meta.frames_coverage` + `frames_coverage_enforced=true`. Added 7 tests in `tests/test_nf_20261122_04_size_premium.py` (defaults, CLI, deterministic 52-quarter window CY2013Q4–CY2026Q3, 12-quarter rejection, 52-quarter acceptance, and `main` wiring that rejects the legacy window).
- What did NOT change: `src/qtr`, gates, thresholds, frozen numbers, the committed H199 artifact/verdict (still coverage-invalid), workflows, H-IDs (still H201), and the CIK map. The corrected re-run was NOT authorized/performed; no new H-ID or H202 fabricated.
- Verification (first-hand, uncommitted working tree):
  - focused H199 (`tests/test_nf_20261122_04_size_premium.py tests/test_diagnose_h199_feature_coverage.py`) → **34 passed / 0 failed** (0.82s) (27 prior + 7 new).
  - broader probe/schema/inventory/contract set (`-k "probe or schema or inventory or contract or gates_patch"`) → **1306 passed / 1 skipped / 0 failed** (66.19s; the skip is the known constant-position test).
  - full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5759 passed / 48 skipped / 0 failed** (473.80s / 7:53) (baseline 5752 + 7 new).
  - `tests/test_runner_import_contract.py` → **316 passed / 0 failed**.
  - `python scripts/diagnose_h199_feature_coverage.py` → exit 0; `--strict` → exit 1 (`walk_forward_invalid: true`), so the committed artifact remains flagged coverage-invalid.
  - `python run_nf_20261122_04_size_premium.py --help` shows `--frames` / `--require-coverage`; `verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `ruff check` / `ruff format --check` on `src tests run_*.py scripts` → clean (412 files).
- Files changed (uncommitted; inspect `git diff` before any commit): `run_nf_20261122_04_size_premium.py` (+112/−2 net across the hunk set) and `tests/test_nf_20261122_04_size_premium.py` (+60). No other files.
- What remains unresolved: the corrected H199 re-run itself (needs maintainer authorization); the gates patch still not landed; H202 still not authorized. The committed H199 artifact remains coverage-invalid / not a clean walk-forward and must not be cited as a clean REJECT.
- Do NOT Repeat: do not re-run H199 with the 12-quarter window; do not modify the frozen H199 artifact/verdict to "fix" the zero grid; do not fabricate H202 or a new equity cross-section; do not edit `.github/workflows/**` in a commit; do not re-run the full suite unchanged again (5759/48/0 recorded); do not re-probe exhausted sources or revert the CIK map fix.
- Precise next task for the next agent (Cycle 1124):
  1. If the maintainer authorizes the corrected H199 re-run: run `python run_nf_20261122_04_size_premium.py --frames 52 --require-coverage` (optionally `--out <dir>`) on the cached price panel + fresh SEC frames (~52 throttled requests). The guard is automatic and should pass; then run the diagnostic (should report `walk_forward_invalid: false` for the new artifact), the focused 34, and the full suite excluding the gated workflow test. Record under a new H-ID or an explicit H199-correction amendment, updating `HYPOTHESIS_SPEC.md`/`AGENTS.md`/the register together. If the guard fails, stop and report the coverage evidence; do not bypass it.
  2. If the workflow patch lands (live gates sha256 becomes `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite; expected **5762 passed / 48 skipped / 0 failed** (5755 patched baseline + 7 new).
  3. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
  4. Otherwise: preserve the tree, run the focused 34 and the diagnostic, and await maintainer action. Do not re-run the full suite unchanged, re-run H199 with 12 quarters, modify the frozen H199 artifact/verdict, re-probe exhausted sources, re-add the CIK cache extras merge, revert the CIK map fix, or invent a family. Do not change the CIK map further without maintainer direction.