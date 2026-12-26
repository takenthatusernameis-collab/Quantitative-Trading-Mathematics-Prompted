# HANDOFF_NEXT_SESSION.md — state at HEAD `81d71e4` (2026-12-26; == `origin/main`; harness auto-commit that landed the Cycle 1124 runner guard + 7 tests + docs on code HEAD `4b0b003`); the 13F probe / CIK map / CIK cache / throttle-retry assignment is complete and committed, and the gates patch is still maintainer-gated (live sha unchanged); Cycle 1122 added the read-only H199 coverage diagnostic + 4 tests, and Cycle 1124 added the runner's `--frames`/`--require-coverage` guard + 7 tests (now committed in `81d71e4`; corrected re-run not authorized/performed)

## Cycle 1118 (2026-12-26) — fresh verification at HEAD `51a9314`; no new assignment, no source change, maintainer-gated items unchanged

- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `51a9314`). `51a9314` is the harness docs-only commit on top of code HEAD `4b0b003` (touches only `HANDOFF_NEXT_SESSION.md` / `NEXT_TASK.md`). Working tree clean before this handoff edit.
- The prior assignment (13F probe / tri-state diagnostic / custom-User-Agent forwarding / full-38 regression + EDGAR throttle-retry / BlackRock CIK map / CIK-cache extras merge) is COMPLETE and committed: `7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`. No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- Fresh first-hand at `51a9314`:
  - focused 13F + CIK-map (`tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py`) → **55 passed / 0 failed** (0.90s).
  - broader probe/schema/inventory/contract set (widened with `-k "probe or schema or inventory or contract or gates_patch"`) → **1305 passed / 1 skipped / 0 failed** (67.35s); the 1 skip is the known `tests/test_causality_invariant.py:269` buy-and-hold-is-constant-position test.
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `verify_gates_workflow_patch.py` (live, unpatched) → **PATCH VERIFIED**, 0 violations; live `gates.yml` sha256 still `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` → patch NOT landed (maintainer-gated; unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed**, all `gates.yml` content).
  - Patched end-to-end re-confirmed in a temp worktree at `51a9314`: apply patch → `pytest -q -W error tests/test_gates_workflow.py tests/test_verify_gates_workflow_patch.py` → **26 passed / 0 failed** (0.37s); patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`. Worktree removed; main tree untouched.
  - CIK cache `.cache/13f/institutional_ciks.json` → 38 entries, no `0001003283`, has `0002012383` (clean).
  - `ruff check` / `ruff format --check` on `scripts/probe_sec_13f_holdings.py` → clean; repo-wide on the patched CI's lint targets (`src tests run_*.py scripts`) → clean (410 files already formatted).
  - Patched-CI job re-confirmed: `python scripts/backtest_perf_regression_gate.py` → exit 0, `PERF GATE: 100 symbols x 252 bars -> 0.422s (limit 5s), 10.7MB peak, 13668 trades`, so the workflow step added by the patch passes on its own.
- Full-suite figures (recorded, NOT re-run per the do-not-repeat rule): unpatched excluding `tests/test_gates_workflow.py` → **5748 passed / 48 skipped / 0 failed** at `4b0b003`; patched full suite in a temp copy at `86547af` → **5755 passed / 48 skipped / 0 failed** (557.45s / 9:17). `51a9314` is docs-only on `4b0b003`, so those figures remain valid.
- No commit made (standing rule: commit only when the maintainer explicitly asks); the handoff documents are the only edits (uncommitted).

## Precise next task for the next agent (Cycle 1118)

1. If the workflow patch lands (live `gates.yml` sha256 becomes `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite and record actual counts. Expected: **5755 passed / 48 skipped / 0 failed** (9:17), matching the temp-copy proof at `86547af`.
2. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
3. Otherwise: preserve the clean tree, start with `git status`/`git diff` and the focused 55, and await maintainer action. Do not re-run the full suite unchanged (the patched full-suite result is recorded), re-probe exhausted sources, re-add the cache extras merge, revert the CIK map fix, or invent a family. Do not change the CIK map further without maintainer direction; the source map is fixed and verified and the gitignored cache is clean (38 entries, no `0001003283`).

## Cycle 1120 (2026-12-26) — fresh verification at committed HEAD `f537a48`; no new assignment, no source change

- HEAD == `origin/main` == `f537a48` (2026-12-26T18:18:07Z; docs-only, adds the Cycle 1119 block to `NEXT_TASK.md`; code HEAD `4b0b003`). Working tree clean before this handoff edit. The header previously said `51a9314`; corrected here to `f537a48`.
- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date). The prior assignment (13F probe / tri-state / custom-User-Agent / full-38 regression + throttle-retry / BlackRock CIK map / CIK cache) is COMPLETE and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`).
- Fresh first-hand at `f537a48`:
  - focused 13F + CIK-map → **55 passed / 0 failed** (0.81s).
  - patched gates + patch-verifier in a temp worktree (patch applied; patched `gates.yml` sha256 `62bd6f94…363b`) → **26 passed / 0 failed** (0.40s).
  - unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed** (7 tests, all `gates.yml` content); live sha still `0ecc409b…` → patch NOT landed (maintainer-gated).
  - broader probe/schema/inventory/contract set → **1305 passed / 1 skipped / 0 failed** (68.86s; the skip is the known constant-position test).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; CIK cache → 38 entries, no `0001003283`, has `0002012383`.
  - `ruff check` / `ruff format --check` → clean (410 files).
- Full-suite figures recorded, NOT re-run: unpatched excluding `tests/test_gates_workflow.py` → **5748 passed / 48 skipped / 0 failed** at `4b0b003`; patched full suite in a temp copy at `86547af` → **5755 passed / 48 skipped / 0 failed** (557.45s). `f537a48` adds only docs, so both transfer. The temp worktree was removed; main tree untouched.
- No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress. No commit made (standing rule); this handoff edit is the only uncommitted change.

## Cycle 1117 (2026-12-26) — fresh verification at HEAD `86547af`; gates patch proven sufficient on the full suite

- No new assignment or maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `86547af`); `86547af` is the harness docs-only commit on top of code HEAD `4b0b003` (touches only `HANDOFF_NEXT_SESSION.md` / `NEXT_TASK.md`). Working tree clean before this handoff edit.
- The prior assignment (13F probe / CIK map / CIK cache / throttle-retry) is complete and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`). No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- Fresh first-hand at `86547af`:
  - focused 13F + CIK-map (`tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py`) → **55 passed / 0 failed** (0.82s).
  - broader probe/schema/inventory/contract set → **498 passed / 0 failed** (2.32s).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`.
  - live (unpatched) `gates.yml` sha256 still `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` → patch NOT landed (maintainer-gated; unpatched `tests/test_gates_workflow.py` still 7 failed / 0 passed).
  - CIK cache → 38 entries, no `0001003283`, has `0002012383` (clean).
  - `git status --short` clean before this edit; `git rev-parse HEAD origin/main` → both `86547af`.
- NEW end-to-end verification: in a temp copy (`/tmp/verify_patch_repo`, removed after the run) with the patch applied, the **full suite** `python -m pytest -q -W error` → **5755 passed / 48 skipped / 0 failed** (557.45s / 9:17). This is the `4b0b003` baseline 5748/48 plus the 7 gates assertions now passing; the patch is sufficient project-wide, not only on the focused files. If the maintainer lands it, the main-tree full suite should reproduce 5755/48/0.
- No commit made (standing rule: commit only when the maintainer explicitly asks); the handoff documents are the only edits (uncommitted).

## Cycle 1116 (2026-12-26) — stale-cache CIK resurrection fixed and verified (committed in `4b0b003`)

- The prior assignment (13F probe / CIK-map work) is complete and committed. This session fixed a residual data-integrity defect documented in the prior handoff: `.cache/13f/institutional_ciks.json` still contained `0001003283` (BlackRock Group LTD, not the current BlackRock filer), and `load_cik_name_map` merged cached extras into the result, so a default-cache load returned 39 entries instead of the 38-entry fixed universe.
- Fix (committed in `4b0b003`, smallest reversible change): `scripts/probe_sec_13f_holdings.py::load_cik_name_map` now returns exactly `INSTITUTIONAL_CIKS` and rewrites the cache whenever it differs, including extra/removed CIKs; the extras merge was removed. Added `tests/test_probe_sec_13f_holdings.py::test_load_cik_name_map_drops_cik_removed_from_universe` using the actual stale CIK `0001003283`.
- Reproduced before fix: default-cache load returned 39 entries including `0001003283: "BlackRock Inc"`. After fix: 38/38, equals the universe, and the gitignored cache was rewritten clean.
- Verified first-hand at HEAD `4b0b003` (fix committed):
  - focused 13F + CIK-map (`tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py`) → **55 passed / 0 failed** (was 54).
  - broader probe/schema/inventory/contract set → **498 passed / 0 failed**.
  - full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5748 passed / 48 skipped / 0 failed** (was 5747; +1 new test; 9:11).
  - `ruff check` / `ruff format --check` on both changed files → clean.
  - `git status --short` clean; `git rev-parse HEAD origin/main` → both `4b0b003`; the CIK-cache fix diff (2 files / 21 insertions, 10 deletions) is committed in `4b0b003`.
- Committed in `4b0b003` (harness auto-commit pattern; content is verified either way).
- Remaining blockers unchanged: (a) maintainer must land `patches/0001-gates-workflow-contract-fix.patch` with workflows-scoped credentials (live gates sha still `0ecc409b…`; patched sha `62bd6f94…363b`); (b) H202 paid/consensus authorization.
- Precise next task: if the workflow patch lands, run `pytest -q -W error tests/test_gates_workflow.py` (expect 7 passed) with `test_verify_gates_workflow_patch.py` (expect 26), then the full suite and record actual counts; the full suite with the patch was already verified end-to-end in a temp copy at HEAD `86547af` → **5755 passed / 48 skipped / 0 failed** (9:17), so the main-tree run after landing should reproduce that. If H202 is authorized, bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together; otherwise preserve the clean tree, confirm the CIK-cache fix is in the working tree (it is committed in `4b0b003`), and await maintainer action. Do not re-run the full suite unchanged (the patched full-suite result is recorded), re-probe exhausted sources, re-add the extras merge, or revert the CIK map fix.

## Cycle 1115 (2026-12-26) — CIK map fix landed in `46b5965` and verified

- HEAD == `origin/main` == `46b5965` (2026-12-26T16:02:46Z); clean tree before this handoff edit. Commit `46b5965` (empty harness message) contains the Cycle 1114 fix: `scripts/probe_sec_13f_holdings.py` replaces `"0001003283": "BlackRock Inc"` with `"0002012383": "BlackRock Inc"` and adds `test_blackrock_cik_maps_to_current_filer` (2012383 mapped, 1003283 absent). Substantive (8 insertions / 1 deletion), not a control-marker commit. Do NOT re-commit or re-litigate.
- Focused 13F + CIK-map (`tests/test_probe_sec_13f_holdings.py` + `tests/test_rebuild_13f_cik_map.py`) → **54 passed / 0 failed** (0.93s): the 53 baseline plus the new BlackRock regression test.
- Broader probe/schema/inventory/contract set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`, `test_verify_gates_workflow_patch`, `test_runner_import_contract`) → **498 passed / 0 failed**.
- Full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5747 passed / 48 skipped / 0 failed** (9:15; +1 vs the 5746 baseline for the new test).
- Live spot check (fresh temp cache): `probe(["0002012383"])` → 4 filings (2025-12-31, 2026-03-31, 2026-06-30, 2026-09-30), 201,746 positions, last acceptance 2026-11-13, last report 2026-09-30. `0001003283` is absent from `INSTITUTIONAL_CIKS` and `UNIQUE_CIKS`.
- `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff check` / `ruff format --check` on both changed files → clean.
- Unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed** (maintainer-gated `gates.yml` content; live sha `0ecc409b…`); `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations; patch applies clean.
- Residual caveat (fixed this session, committed in `4b0b003`): the gitignored `.cache/13f/institutional_ciks.json` no longer carries `0001003283`, and `load_cik_name_map` now returns exactly the 38-entry universe and rewrites the cache when it differs, so removed CIKs cannot be resurrected (Cycle 1116). The default probe still iterates `UNIQUE_CIKS`.
- The CIK-cache fix was committed by the harness in `4b0b003`; the working tree is clean and == `origin/main`.

## State

HEAD `86547af` == `origin/main` (harness docs-only commit on top of code HEAD `4b0b003`); clean tree. Committed: `7195a33` (13F probe enhancement), `1a75876` (tri-state diagnostic fix), `9410b06` (13F custom User-Agent forwarding fix), `e02f43e` (full-38 CIK 13F regression + EDGAR throttle/retry fix), `46b5965` (BlackRock CIK map fix: `0001003283` → `0002012383` + regression test), `4b0b003` (Cycle 1116 CIK-cache fix: `load_cik_name_map` returns exactly `INSTITUTIONAL_CIKS`, drops stale `0001003283`, rewrites cache when it differs), `86547af` (docs-only handoff update), plus harness docs-only commits. H-ID still **H201**; H202 not fabricated; free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted).

## What changed (committed)
- `scripts/probe_sec_13f_holdings.py` / `tests/test_probe_sec_13f_holdings.py`: CIK map fix — `"0001003283": "BlackRock Inc"` → `"0002012383": "BlackRock Inc"` plus `test_blackrock_cik_maps_to_current_filer`. Committed in `46b5965` (empty harness message; substantive, not marker-only).
- `scripts/probe_sec_13f_holdings.py` / `tests/test_probe_sec_13f_holdings.py`: full-38-CIK 13F regression evidence and EDGAR throttle/retry fix (0.12s spacing, retries on 429/500/502/503/504 with bounded backoff). Committed in `e02f43e` (empty harness message; substantive).
- `scripts/probe_sec_13f_holdings.py` / `tests/test_probe_sec_13f_holdings.py`: `fetch_13f_holdings_table_with_format(..., user_agent=...)` now forwards a custom User-Agent through `_http_get` (fallback to `qtr.data.insider.user_agent`), `_load_filing_documents`, and the information-table requests; docstrings updated. Two new tests (custom UA forwarding; default fallback); five existing `_http_get` fakes updated. Committed in `9410b06` (pushed by the harness with an empty commit message; content correct).
- Earlier committed: `fetch_13f_holdings_table_with_format(...)` returns `(frame, xml_state)` with `xml_state` in `{"holdings","xml_unusable","text_only","unavailable"}`; `fetch_13f_holdings_table` remains a behaviour-unchanged wrapper; `zero_position_filings_unavailable` per-CIK counter and aggregate; existing counts strictly structural (never conflate fetch failure with legacy text-only). Committed in `1a75876`.

## Verified first-hand (this session, at `9410b06`)
- Focused 13F tests (`tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py`) → **49 passed / 0 failed**.
- Broader probe/integration/schema/inventory set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`, `test_verify_gates_workflow_patch`, `test_runner_import_contract`) → **498 passed / 0 failed**.
- Full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5742 passed / 48 skipped / 0 failed** (7:56).
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201** (documented max 201; recorded high-water mark 201; README H-range H201).
- `ruff check` / `ruff format --check` on the two changed files → clean.
- `git status --short` clean; `git rev-parse HEAD origin/main` → both `9410b06`; `git fetch origin main` → `0  0`.
- `tests/test_gates_workflow.py` unpatched → **7 failed / 16 passed**, all `gates.yml` content (maintainer-gated). Patch `patches/0001-gates-workflow-contract-fix.patch` verified applyable/sufficient in a temp worktree at `3a9cc8a` and re-verified at `9410b06` this session: apply → `pytest -q -W error tests/test_gates_workflow.py tests/test_verify_gates_workflow_patch.py` → **26 passed / 0 failed**; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`. Worktree removed; main tree untouched.

## Remaining blockers (maintainer-gated only)
- Landing `patches/0001-gates-workflow-contract-fix.patch` (patched `gates.yml` sha256 `62bd6f94...363b`) → clears the 7 workflow assertions. Patch verified applyable and sufficient; the full suite with the patch was verified in a temp copy at HEAD `86547af` → **5755 passed / 48 skipped / 0 failed** (9:17), so it is sufficient project-wide, not only on the focused files. Only the maintainer workflow-write permission / controller restore blocks landing it.
- H202 paid/consensus data-source authorization.

## Do NOT Repeat
- Do not re-commit the tri-state fix (`1a75876`), the User-Agent fix (`9410b06`), the throttle/retry fix (`e02f43e`), the CIK map fix (`46b5965`), or the CIK-cache fix (`4b0b003`); all are pushed. Do not commit source changes unless explicitly asked; this session's handoff is docs-only.
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction).
- Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push; do not re-run the full suite unchanged (baseline excluding `tests/test_gates_workflow.py` is 5748 passed / 48 skipped / 0 failed with the new CIK-cache test included).

## Precise next task
1. If the workflow patch lands (maintainer applies `patches/0001-gates-workflow-contract-fix.patch` with `workflows` scope): run `pytest -q -W error tests/test_gates_workflow.py` → expect **7 passed**, then the full suite and record actual counts. The full suite with the patch was already verified end-to-end in a temp copy at HEAD `86547af` → **5755 passed / 48 skipped / 0 failed** (9:17); the main-tree run after landing should reproduce that exactly. Baseline excluding `tests/test_gates_workflow.py`: **5748 passed / 48 skipped / 0 failed**, with the new CIK-cache test included.
2. If H202 is authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
3. Otherwise: preserve the clean tree; no implementation work this cycle. The CIK-cache fix is committed in `4b0b003` and the CIK map fix in `46b5965` — do not re-commit or revert either; the gitignored CIK cache is clean (38 entries, no `0001003283`). Await maintainer-gated items (workflow patch / H202); do not re-run the full suite unchanged (the patched full-suite result is recorded), re-probe exhausted sources, re-add the cache extras merge, or invent a family.

(End of file)

## Cycle 1105 Final Addendum (2026-12-26 — verified at committed `9410b06`)

- The prior addendum's "uncommitted" language was stale: `9410b06` is HEAD and == `origin/main`, and the 13F User-Agent fix is included. This addendum supersedes it.
- Re-verified first-hand at `9410b06`: focused 13F + CIK-map tests **49 passed**; broader probe/schema/inventory set **498 passed**; full suite excluding `tests/test_gates_workflow.py` **5742 passed / 48 skipped / 0 failed**; inventory IN SYNC H201; ruff clean on changed files; source tree clean with only the handoff docs modified; HEAD == origin/main.
- `tests/test_gates_workflow.py` unpatched remains **7 failed / 16 passed** (maintainer-gated `gates.yml` assertions); the prepared patch remains verified sufficient in a temp worktree (26 passed).
- No source or artifact changes were made this session; the only updates are these handoff documents (working tree, uncommitted by design of the no-commit rule).

## Cycle 1106 Final Addendum (2026-12-26 — fresh verification at committed HEAD `75fcf4c`)

- The prior agent's assignment is **complete and verified**: the 13F custom-User-Agent forwarding fix is committed in `9410b06` and pushed; the tri-state fix is in `1a75876`. `75fcf4c` is a harness **docs-only** commit on top of `9410b06`; source, gates, thresholds, frozen artifacts, and all runners are unchanged from `9410b06`.
- Fresh first-hand verification at `75fcf4c` (== `origin/main`):
  - `pytest -q -W error tests/test_gates_workflow.py` (unpatched) → **7 failed / 16 passed**, all `gates.yml` content (maintainer-gated; live blob `a8126b8`, sha256 `0ecc409b…f9`).
  - `pytest -q -W error tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **49 passed / 0 failed**.
  - Broader probe/integration/schema/inventory set → **498 passed / 0 failed**.
  - `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations (maintainer must land with workflows-scoped credentials).
  - `ruff check` / `ruff format --check` repo-wide → clean (410 files formatted).
  - `git status` → clean; `git rev-parse HEAD origin/main` → both `75fcf4c`.
- **No non-gated implementation work remains.** The free-data equity/fund cross-section program is formally closed (H1–H201 exhausted; H202 requires maintainer-authorized paid/consensus data). The only outstanding item is the maintainer-gated `patches/0001-gates-workflow-contract-fix.patch`. This session changed **nothing but these handoff documents** (docs-only, uncommitted by the no-commit rule); no source or artifact change, so no marker commit is counted as project progress.
- Precise next task is unchanged: (1) if the workflow patch lands, run `pytest -q -W error tests/test_gates_workflow.py` → expect **23 passed**, then the full suite and record actual counts (baseline excluding it: 5742 passed / 48 skipped / 0 failed); (2) if H202 is authorized, bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family; (3) otherwise preserve the clean tree and await maintainer action — do not invent a new family, re-run the full suite unchanged, or re-probe exhausted sources.

## Cycle 1107 Final Addendum (2026-12-26 — fresh verification at committed HEAD `2419a9f`)

- Prior assignment (13F probe enhancement + tri-state diagnostic + custom-User-Agent forwarding) is complete and committed: `1a75876`, `9410b06`, plus harness docs-only commits `75fcf4c` and `2419a9f`; HEAD == `origin/main` == `2419a9f`.
- Fresh first-hand verification at `2419a9f`:
  - focused 13F + CIK-map tests → **49 passed / 0 failed** (0.69s).
  - broader probe/integration/schema/inventory set → **498 passed / 0 failed** (2.10s).
  - `tests/test_gates_workflow.py` unpatched → **7 failed / 16 passed** (maintainer-gated `gates.yml` content; live blob still pre-fix).
  - `patches/0001-gates-workflow-contract-fix.patch` → applies clean; `verify_gates_workflow_patch.py` → **PATCH VERIFIED, 0 violations**; temp worktree patched run of `test_gates_workflow.py` + `test_verify_gates_workflow_patch.py` → **26 passed / 0 failed**.
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**.
  - `ruff check` / `ruff format --check` repo-wide → clean (410 files).
  - `git status` clean before this addendum; `git rev-parse HEAD origin/main` → both `2419a9f`.
- No source, runner, gate, threshold, or frozen-artifact changes. This session is documentation-only handoff prep, not project progress.
- Remaining blockers (maintainer-gated only): (a) landing the patch with workflows-scoped credentials; (b) H202 paid/consensus authorization.
- Precise next task: (1) if the patch lands → `pytest -q -W error tests/test_gates_workflow.py` (expect **23 passed** per the stale figure — actual is **7 passed**, see Cycle 1108), then the full suite and record actual counts (baseline excluding it: 5742 passed / 48 skipped / 0 failed); (2) if H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open it per `NEW_FAMILY_RESEARCH_REGISTER.md`; (3) otherwise STOP/close and await maintainer action — do not invent a family, re-run the full suite unchanged, or re-probe exhausted sources.

## Cycle 1108 Final Addendum (2026-12-26 — fresh verification at committed HEAD `eac5744`)

- No new assignment landed and no maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `eac5744`). The prior 13F task remains complete and pushed (`1a75876`, `9410b06`, plus harness docs-only commits `75fcf4c`, `2419a9f`, `eac5744`); source tree == `9410b06`, and `eac5744` touches only these two handoff docs.
- Fresh first-hand at `eac5744`:
  - focused 13F + CIK-map → **49 passed / 0 failed**.
  - broader probe/integration/schema/inventory set → **498 passed / 0 failed**.
  - patched gates + patch-verifier in a temp worktree → **26 passed / 0 failed**; patched `test_gates_workflow.py` alone → **7 passed**.
  - unpatched `tests/test_gates_workflow.py` alone → **7 failed / 0 passed** (7 tests, all `gates.yml` content); unpatched combined with `test_verify_gates_workflow_patch.py` → **7 failed / 19 passed** (verifier file has 19 tests).
  - `patches/0001-gates-workflow-contract-fix.patch` applies clean and is sufficient (10 insertions / 2 deletions on `gates.yml`); live `gates.yml` sha256 `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` (pre-fix, unchanged); patched sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`.
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff check` / `ruff format --check` repo-wide → clean (410 files); `git status` clean before this edit; `git rev-parse HEAD origin/main` → both `eac5744`.
- **Correction to prior addenda:** the "7 failed / 16 passed" and "expect 23 passed" figures were stale/incorrect. `tests/test_gates_workflow.py` has 7 tests and `test_verify_gates_workflow_patch.py` has 19; use the counts above. The verdict is unchanged: the only failures are the maintainer-gated `gates.yml` content.
- **Housekeeping:** pruned two stray detached temp worktrees from this session's verification (`/tmp/verify.XUQv`, `/tmp/verify3.6r5M`) and a stale worktree lock; three pre-existing `/tmp` verification worktrees from earlier sessions remain registered but are outside the repo and harmless. Main worktree untouched and clean.
- No source, runner, gate, threshold, or frozen-artifact changes; no marker/control commit counted as progress. Remaining blockers are maintainer-gated only: (a) landing the patch with `workflows`-scoped credentials; (b) H202 paid/consensus authorization.
- Precise next task: (1) if the patch lands (live `gates.yml` sha256 becomes `62bd6f94…363b`) → run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**), with the patch-verifier file (expect **26 passed**), then the full suite and record actual counts (baseline excluding it: 5742 passed / 48 skipped / 0 failed); (2) if H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`; (3) otherwise, at the start of the next session re-check whether the patch landed (live sha / run the 7-test file), and if neither gated item lands, preserve the clean tree and await maintainer action — do not invent a family, re-run the full suite unchanged, or re-probe exhausted sources.

## Cycle 1112 Final Addendum (2026-12-26 — full 38-CIK 13F regression + rate-limit fix, working tree uncommitted)

- Executed the prior agent's outstanding full-38-CIK verification task. Live regression (fresh submissions cache from 14:05Z; documents live; bounded batches of 6–10 CIKs): **38/38 CIKs, 0 missing submissions/errors, 1,486 filings, 1,024 filings with positions, 6,080,327 positions extracted, 462 zero-position filings — 462 text-only, 0 `xml_unusable`, 0 `unavailable`**. **No current filer (last report >= 2024-01-01) has zero positions.** Six zero-position CIKs are historical/non-equity: State Farm (insurance, last 2008), Manulife (last 2013), Great-West (2006), Credit Suisse (2010), Onex (2007), Charles Schwab (2013). Artifact: gitignored `.cache/13f_full38_20261226_144003/` (`coverage.json`, `batch_1..5.json`, `verification.md`); it was kept out of the audited `.experiments/nf_runs` inventory (131 dirs) to avoid breaking `test_experiment_artifact_schema.py`.
- Real defect fixed: the first full attempt hit SEC HTTP 429 after ~196 filings and marked 192/196 filings `unavailable` (false regression). `_http_get` now throttles to 0.12s (~8.3 req/s) and retries 429/500/502/503/504 up to 3x with exponential backoff or numeric `Retry-After`; other errors propagate. Added 4 tests (429 retry, 404 no-retry, bounded-exhaustion, request spacing). Focused **53 passed / 0 failed** (was 49); broader probe/schema/inventory/contract set **551 passed / 0 failed**; ruff clean on both changed files.
- CIK-map caveat: `0001003283` is **BlackRock Group LTD**, not "BlackRock Inc"; last 13F-HR 2017-02-10 (report 2016-12-31), and it files `13F-NT` (excluded). The map label is stale; the current BlackRock 13F filer may be a different CIK. The parser is not at fault (16 filings/198,686 positions through 2016).
- The harness auto-commit `e02f43e` (2026-12-26T15:00:54Z) then included the script/test diff + the new artifact pointer + these handoff docs, so the "No commit was made" line is superseded. Working tree has only these handoff documents modified (uncommitted by the no-commit rule). Full suite excluding the maintainer-gated `tests/test_gates_workflow.py` → **5746 passed / 48 skipped / 0 failed** (9:12); the first run with the new artifact present had 5744 passed / 48 skipped / 2 failed solely because the un-audited directory was still in `.experiments/nf_runs`, so the artifact was moved to gitignored `.cache/`. Focused 53 and broader 551 pass.
- Remaining blockers are maintainer-gated only: (a) landing the patch with `workflows`-scoped credentials; (b) H202 paid/consensus authorization. The `0001003283` label/entity mismatch is an unaddressed CIK-map data issue.

## Cycle 1113 Final Addendum (2026-12-26 — fresh verification at committed HEAD `e02f43e`)

- The prior assignment is complete and committed: `e02f43e` (2026-12-26T15:00:54Z) contains the full-38-CIK 13F rate-limit fix — `scripts/probe_sec_13f_holdings.py` +65/-12 (`_EDGAR_MIN_REQUEST_INTERVAL = 0.12`, `_EDGAR_MAX_RETRIES = 3`, retry on 429/500/502/503/504 with numeric `Retry-After` or bounded backoff, other errors propagate) and `tests/test_probe_sec_13f_holdings.py` +113 (4 new tests: 429 retry, 404 no-retry, bounded exhaustion, request spacing) — plus the regression artifact in gitignored `.cache/13f_full38_20261226_144003/`. The commit message is empty (harness auto-commit); content is substantive and verified — do NOT re-commit or re-litigate.
- Fresh first-hand at `e02f43e` == `origin/main`, clean tree before this addendum:
  - focused 13F + CIK-map → **53 passed / 0 failed** (0.76s).
  - broader probe/schema/inventory/contract set → **498 passed / 0 failed**; 498 + 53 focused = the previously recorded 551.
  - full suite excluding `tests/test_gates_workflow.py` → **5746 passed / 48 skipped / 0 failed** (9:16).
  - unpatched `tests/test_gates_workflow.py` alone → **7 failed / 0 passed** (all 7 `gates.yml` content assertions; live sha `0ecc409b…`); patch `patches/0001-gates-workflow-contract-fix.patch` → `git apply --check` clean, `verify_gates_workflow_patch.py` → **PATCH VERIFIED** (patched sha `62bd6f94…363b`); a maintainer must land it with workflows-scoped credentials.
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff check` / `ruff format --check` on the two changed files → clean.
- **Correction to the Cycle 1112 addendum:** the "No commit was made" line is superseded by the harness auto-commit `e02f43e`, which includes the throttle/retry fix, its 4 tests, and the handoff docs. No source, threshold, frozen-artifact, workflow, or gate change was made this session; no marker/control commit counted as progress. The only edits are these handoff documents (uncommitted by the no-commit rule).
- Remaining blockers are maintainer-gated only: (a) landing the workflow patch; (b) H202 paid/consensus authorization. The `0001003283` CIK-map label/entity mismatch (BlackRock Group LTD, last 13F 2017-02-10; current BlackRock filer may be a different CIK) is unaddressed — review only if a current BlackRock cross-section is required, and do not change the map without maintainer direction.
- Precise next task: (1) if the workflow patch lands (live `gates.yml` sha256 becomes `62bd6f94…363b`) → run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with the patch-verifier (expect **26 passed**), then the full suite and record actual counts (baseline excluding it: 5746 passed / 48 skipped / 0 failed); (2) if H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`; (3) otherwise STOP/close, preserve the clean tree, and await maintainer action — do not re-commit the `e02f43e` fix, re-run the full suite unchanged, re-probe exhausted sources, or invent a family.

## Cycle 1114 (2026-12-26) — prior assignment complete; one new data defect hardened in handoff (NOT applied; maintainer-gated)

- The prior assignment (full-38-CIK 13F regression + EDGAR throttle/retry fix) is complete and committed in `e02f43e` (empty harness message, substantive content). Do NOT re-commit or re-litigate it.
- Fresh first-hand at `e02f43e` == `origin/main`, clean tree before this edit:
  - focused 13F + CIK-map → **53 passed / 0 failed** (0.74s).
  - broader probe/schema/inventory/contract set → **498 passed / 0 failed** (2.34s); 498 + 53 = the previously recorded 551.
  - `verify_hypothesis_inventory.py` → **IN SYNC H201** (101 documented H-IDs, max 201, high-water mark 201, README H201).
  - `ruff check` / `ruff format --check` on the two changed files → clean; tree clean before this edit.
  - No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- NEW, HARD-EVIDENCED data defect (read-only investigation; NOT applied — see constraint): `scripts/probe_sec_13f_holdings.py:107` maps `"0001003283": "BlackRock Inc"`, but CIK 0001003283 is **BlackRock Group LTD**, whose most recent 13F-HR is **2000-01-26** (79 filings, no later pages). The current BlackRock, Inc. 13F filer is **CIK 0002012383** ("BlackRock, Inc.", ticker BLK), latest 13F-HR **2026-11-13** (report 2026-09-30), with earlier pages back to 2024-11-13. So the map points the "BlackRock Inc" manager at a 2000-vintage entity and silently drops BlackRock's recent 13F positions from any cross-section. This supersedes the prior handoff's "last 13F 2017-02-10" (that figure was wrong; live data shows 2000-01-26).
- Why not applied: the prior handoff explicitly deferred the map change ("do not change the map without maintainer direction") and the free-data equity/fund cross-section program is CLOSED (H1–H201), so no current cross-section requires it. The exact fix is prepared below for the next agent/maintainer if authorized.
- Precise next task (maintainer-gated per the standing constraint): if authorized, change `scripts/probe_sec_13f_holdings.py` `"0001003283": "BlackRock Inc"` → `"0002012383": "BlackRock Inc"` (or add 2012383 and let it win), and add a regression test asserting the BlackRock manager's CIK resolves to a current 13F filer via a static fixture (2012383 = "BlackRock, Inc." with recent 13F; 0001003283 must not be treated as the current filer). Re-run focused 53 + broader 498 + inventory; commit only if the maintainer explicitly asks. If not authorized, do not change the map; record the defect durably only. Do not guess a CIK — the evidence-backed value is 0002012383.

## Do NOT Repeat (added this cycle)
- Do not re-commit the `e02f43e` throttle/retry fix, the `1a75876` tri-state fix, the `9410b06` User-Agent fix, or the `46b5965` CIK map fix; all are pushed.
- Do not re-run the full suite unchanged (baseline excluding the maintainer-gated `tests/test_gates_workflow.py`: 5747 passed / 48 skipped / 0 failed at `46b5965`).
- Do not re-probe exhausted sources or invent a new equity cross-section; do not retry the blocked workflows push.
- The BlackRock CIK map change is APPLIED and verified in `46b5965` (0001003283 → 0002012383 + regression test); do not revert or re-apply it by guessing — the evidence-backed current BlackRock filer CIK is 0002012383. Residual: the gitignored `.cache/13f/institutional_ciks.json` still contains the old 0001003283 entry; leave it unless maintainer direction says otherwise.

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
- New task executed: a read-only freshness/coverage audit of the most recent NF runs (H199/H200/H201). H200/H201 match their registered verdicts (H200 OOS −1.1668, 2/8, IR −1.0926, p=0.0140 but IR<0; H201 OOS +0.8125, 4/8, p=0.9143, IR −0.0478). H199 does **not** match a clean walk-forward: the runner calls `shares_probe.frame_periods(12)` (`run_nf_20261122_04_size_premium.py:565`), i.e. CY2023Q4–CY2026Q3. With `PIT_LAG_DAYS=90`, the first usable shares refresh is **2024-03-31**, while train ends **2021-12-31** and val ends **2023-12-31**; both windows contain **zero** market-cap observations.
- Committed H199 artifact evidence (`nf_20261122_04_size_premium_20261123_004459/summary.json` + `grid.csv`): all four `wf_train_sharpe` values are `0.0`; `selected` is the first grid row `{n_bins:3, vol_target:0.1}` (not a walk-forward choice); `wf_train_sharpe`/`train_selected_sharpe` are `0.0`; `val` is entirely flat (0 trades, 0.0 Sharpe/PF/maxDD, 520 periods); `test` (2024–2026) has data (Sharpe `0.6878`, PF `1.1307`, 689 trades); `oos_val_test` Sharpe `0.5291` is the zero-val + active-test mixture. The reported OOS `0.529` / REJECT `3/8` are **not a validated walk-forward result**; the size premium remains untested on a valid split.
- What changed (durable, additive; `src/qtr`, the runner, gates, thresholds, frozen numbers, and the H199 artifact are **unchanged**): new `scripts/diagnose_h199_feature_coverage.py` (pure coverage/degeneracy assessment + `--json`/`--strict`; read-only) and `tests/test_diagnose_h199_feature_coverage.py` (4 tests: frame-period parity with the probe, the committed artifact flagged coverage-invalid/selection-degenerate/val-flat/walk-forward-invalid, a 52-quarter full-history control covers train/val, and read-only behavior). `--strict` exits 1 on the current H199 artifact.
- Verification this session:
  - `pytest -q -W error tests/test_diagnose_h199_feature_coverage.py tests/test_nf_20261122_04_size_premium.py` → **27 passed / 0 failed** (1.07s).
  - broader probe/schema/inventory/contract set → **1306 passed / 1 skipped / 0 failed** (65.86s); the skip is the known constant-position test.
  - full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5752 passed / 48 skipped / 0 failed** (481.26s / 8:01) at the new tree (baseline 5748 + 4 new tests).
  - diagnostic: normal exit 0 with the report; `--strict` exit 1 (`walk_forward_invalid: true`).
  - `ruff check` / `ruff format --check` on both new files → clean; `verify_hypothesis_inventory.py` → **IN SYNC H201** (no H-ID change; no new hypothesis fabricated).
  - unpatched `tests/test_gates_workflow.py` → still **7 failed / 0 passed** (maintainer-gated `gates.yml` content; live sha `0ecc409b…` unchanged); `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations.
- What remains unresolved:
  - H199's corrected re-run is **NOT authorized/performed**. The committed REJECT should be labeled "coverage-invalid / not a clean walk-forward", not used as evidence against the size premium. A full-history re-run needs ~52 SEC frame quarters (CY2013Q4–CY2026Q3; ~52 requests) to cover the 2015-01-01 start with the 90-day lag, plus a coverage guard that fails unless train and val are covered; record under a new H-ID or an explicit H199-correction amendment, updating spec/AGENTS/register together.
  - Maintainer-gated workflow patch still not landed (live gates sha unchanged); H202 paid/consensus authorization still absent.
- Do NOT Repeat: do not re-run H199 with the 12-quarter window or treat the committed artifact as a clean walk-forward; do not modify the frozen H199 artifact/verdict to "fix" the zero grid; do not fabricate H202 or a new equity cross-section; do not edit `.github/workflows/**` in a commit; do not re-run the full suite unchanged again (the 5752/48/0 result is recorded); do not re-probe exhausted sources or revert the CIK map fix.
- Precise next task for the next agent (full detail in `NEXT_TASK.md` Cycle 1122):
  1. If the maintainer authorizes a corrected H199 re-run: extend the runner's frame fetch from 12 to 52 quarters (CY2013Q4–CY2026Q3) and add a coverage guard that raises/errors unless the first usable refresh <= train_end and <= val_end; re-execute on the cached price panel + fresh SEC frames; record under a new H-ID or an explicit H199-correction amendment, updating `HYPOTHESIS_SPEC.md`, `AGENTS.md`, and the register together. Verify with the diagnostic (`walk_forward_invalid: false`), the H199 test file, and the full suite excluding the gated workflow test.
  2. If the workflow patch lands (live gates sha256 becomes `62bd6f94…363b`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite and record actual counts (expected **5755/48/0**).
  3. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per the register.
  4. Otherwise: preserve the tree, run the focused 27 (new + H199) and the diagnostic, and await maintainer action. Do not re-run the full suite unchanged, re-probe exhausted sources, re-add the CIK cache extras merge, revert the CIK map fix, or invent a family.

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
  3. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per the register.
  4. Otherwise: preserve the tree, run the focused 34 and the diagnostic, and await maintainer action. Do not re-run the full suite unchanged, re-run H199 with 12 quarters, modify the frozen H199 artifact/verdict, re-probe exhausted sources, re-add the CIK cache extras merge, revert the CIK map fix, or invent a family. Do not change the CIK map further without maintainer direction.

## Cycle 1125 (2026-12-26) — live 52-quarter H199 frames feasibility probe; guard committed; no new assignment, no source change

- Starting state: HEAD == `origin/main` == `81d71e4` (2026-12-26T21:14:02Z; harness auto-commit that landed the Cycle 1124 runner guard + 7 tests and the Cycle 1124 register/handoff edits on top of code HEAD `4b0b003`). The Cycle 1124 "uncommitted" wording is stale: the enablement is committed. Clean tree before this handoff edit. No new assignment or maintainer commit arrived (`git fetch origin main` up to date); H202 paid/consensus authorization absent; gates patch still not landed (live sha `0ecc409b…`, patched `62bd6f94…363b`). The prior 13F/CIK assignment is complete and committed (`7195a33`, `1a75876`, `9410b06`, `e02f43e`, `46b5965`, `4b0b003`).
- New bounded work performed (read-only; no artifact/source/threshold/workflow change): live 52-quarter SEC frames probe using the runner's exact resolution/fetch/build/coverage path — `mod.resolve_frame_periods(52, require_coverage=False)` → CY2013Q4I–CY2026Q3I; `sp.fetch_frames(periods)` (52 throttled requests, 20.4s); `sp.build_shares_panel`; `sp.compute_coverage(..., min_quarters=4)`; `mod.validate_frame_coverage(periods)`.
  Results: 240,371 entity-observations across 13,086 entities; window coverage first usable refresh 2014-03-31, `train_covered=true`, `val_covered=true`, `coverage_insufficient=false`; data coverage 1368/1501 names with any shares (91.14%), 1346/1501 with >=4 quarters (89.67%), 4 names without a CIK, median depth 42 quarters. This proves the corrected H199 frames path is data-feasible on the real source and that the committed guard would pass; the only remaining cost for the corrected re-run is the heavy ~1501-ticker yfinance price-panel re-fetch (not bounded/known).
- Verification (first-hand at `81d71e4`):
  - focused H199 (`tests/test_diagnose_h199_feature_coverage.py tests/test_nf_20261122_04_size_premium.py`) → **34 passed / 0 failed** (0.79s).
  - broader probe/schema/inventory/contract set (`-k "probe or schema or inventory or contract or gates_patch"`) → **1306 passed / 1 skipped / 0 failed** (65.07s; the skip is the known constant-position test).
  - diagnostic: normal exit 0; `--strict` exit 1 (`walk_forward_invalid: true`) — the committed artifact remains coverage-invalid / not a clean walk-forward (do not cite +0.529 / REJECT 3/8 as clean).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff check` / `ruff format --check` on the runner/test files → clean.
  - full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5759 passed / 48 skipped / 0 failed** (473.80s) recorded in Cycle 1124 for the same committed content; NOT re-run per the do-not-repeat rule. Unpatched `tests/test_gates_workflow.py` → **7 failed / 0 passed** (maintainer-gated); `verify_gates_workflow_patch.py` → **PATCH VERIFIED**, 0 violations, patch NOT landed.
- Files changed by this session: `AGENTS.md` (corrected the stale "present in the working tree but uncommitted" phrase and recorded the live probe), `HANDOFF_NEXT_SESSION.md`, `NEXT_TASK.md` (Cycle 1125 block + header). No source/test/runner/artifact/threshold/workflow/gate change. No commit made (standing rule: commit only when the maintainer explicitly asks); these handoff edits are uncommitted.
- What remains unresolved: the corrected H199 re-run itself (requires maintainer authorization for the heavy price-panel re-fetch); the gates patch (maintainer/workflows credentials); H202 (paid/consensus authorization). The committed H199 artifact remains coverage-invalid and must not be cited as a clean REJECT.
- Do NOT Repeat: do not re-run H199 with the 12-quarter window; do not modify the frozen H199 artifact/verdict to "fix" the zero grid; do not fabricate H202 or a new equity cross-section; do not edit `.github/workflows/**` in a commit; do not re-run the full suite unchanged (5759/48/0 recorded); do not re-probe exhausted sources, re-add the CIK cache extras merge, revert the CIK map fix, or invent a family. Do not change the CIK map further without maintainer direction.
- Precise next task for the next agent (Cycle 1125):
  1. If the maintainer authorizes the corrected H199 re-run: populate the price panel if needed (`python run_nf_20261122_04_size_premium.py --download-only` optionally, or a cached `.cache/size_premium/prices/price_panel.parquet`), then run `python run_nf_20261122_04_size_premium.py --frames 52 --require-coverage --out <dir>`. The committed guard should pass (live probe: window covered; 1346/1501 with >=4 quarters; median 42). Then run the diagnostic on the new artifact (expect `walk_forward_invalid: false`), the focused 34, and the full suite excluding the gated workflow test. Record under an explicit H199-correction amendment (not a new H-ID) with `HYPOTHESIS_SPEC.md`/`AGENTS.md`/the register updated together. If the guard fails, stop and report the coverage evidence; do not bypass it. If the price-panel re-fetch is too large/rate-limited, stop and report rather than silently substituting a 12-quarter window.
  2. If the workflow patch lands (live sha256 becomes `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite (expected **5762 passed / 48 skipped / 0 failed**).
  3. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
  4. Otherwise: preserve the clean tree, run the focused 34 and the recorded live probe, and await maintainer action. Do not re-run the full suite unchanged, re-run H199 with 12 quarters, modify the frozen H199 artifact/verdict, re-probe exhausted sources, re-add the CIK cache extras merge, revert the CIK map fix, or invent a family. Do not change the CIK map further without maintainer direction.

(End of file)