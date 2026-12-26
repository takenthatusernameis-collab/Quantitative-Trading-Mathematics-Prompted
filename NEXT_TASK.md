# NEXT_TASK.md — state at HEAD `111e315` (2026-12-26; == `origin/main`); working tree clean; the full-38 13F regression + rate-limit fix is committed in `e02f43e` (docs-only commits `5e09c28`, `111e315` on top; source tree == `e02f43e`).

## Cycle 1115 (2026-12-26) — independent re-verification at HEAD `111e315`

- `git status` → clean tree; HEAD == `origin/main` == `111e315`.
- Focused 13F + CIK-map (`tests/test_probe_sec_13f_holdings.py` + `tests/test_rebuild_13f_cik_map.py`) → **53 passed / 0 failed** (0.76s).
- `ruff check` / `ruff format --check` on `scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py` → clean.
- No non-gated implementation work remains; all open items are maintainer-gated (see below).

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

- The full-38 13F rate-limit fix, its 4 tests, and the new artifact are **committed** in `e02f43e` (empty message, harness auto-commit). The artifact lives in gitignored `.cache/13f_full38_20261226_144003/` so the audited `.experiments/nf_runs` inventory stays at 131 dirs; full suite excluding the maintainer-gated `tests/test_gates_workflow.py` → **5746 passed / 48 skipped / 0 failed**.
- Maintainer-gated only: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials / web UI outside the checkpoint (clears the 7 `tests/test_gates_workflow.py` assertions); (b) H202 paid/consensus data-source authorization for a new strategy family.
- CIK-map `0001003283` label/entity mismatch (BlackRock Group LTD, last 13F 2017) is unaddressed; the current BlackRock 13F filer may be a different CIK.
- Note: `e02f43e` (like `9410b06`) has an empty commit message from a harness auto-commit; its content is correct and verified. The stale "uncommitted" handoff text is superseded by this file.

## Do NOT Repeat

- Do not re-commit the tri-state fix (`1a75876`), the User-Agent fix (`9410b06`), or the throttle/retry fix (`e02f43e`); all are committed/pushed. Re-running the full 38-CIK probe without the throttle/retry hits HTTP 429 after ~196 filings and marks most filings `unavailable` (false regression).
- Do not revert the throttle/retry or remove the 4 new tests; the live full 38-CIK regression (38/38, 0 unavailable, 462/462 text-only zeros) is the evidence.
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction). Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push; do not re-run the full suite unchanged (after the patch lands, run it as verification and record actual counts).

## Precise next task for the next agent

1. If a commit is authorized: the two-file diff is **already committed** in `e02f43e` (empty message, substantive content) — do not re-commit. A follow-up commit only to add a message is optional, not required for correctness, and is not counted as progress.
2. If the workflow patch lands (live `gates.yml` sha256 becomes `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`) → run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) together with `test_verify_gates_workflow_patch.py` (expect **26 passed**), then the full suite and record actual counts (baseline excluding `tests/test_gates_workflow.py`: **5746 passed / 48 skipped / 0 failed**).
3. If H202 is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open the family per `NEW_FAMILY_RESEARCH_REGISTER.md`.
4. Otherwise: preserve the clean tree, start with `git status`/`git diff` (should be clean before handoff edits) and the focused 53, and await maintainer action — do not re-run the full suite unchanged, re-probe exhausted sources, or invent a family. Review the `0001003283` CIK-map label/entity only if a current BlackRock filing/cross-section is required; do not change the map without maintainer direction.

## Cycle 1114 (2026-12-26) — prior assignment complete; new CIK data defect hardened in handoff (NOT applied)

- Prior assignment (full-38-CIK 13F regression + EDGAR throttle/retry fix) is complete and committed in `e02f43e` (empty harness message, substantive content). Do NOT re-commit or re-litigate.
- Fresh first-hand at `e02f43e` == `origin/main`, clean tree before this edit:
  - focused 13F + CIK-map → **53 passed / 0 failed**; broader probe/schema/inventory/contract set → **498 passed / 0 failed** (498 + 53 = 551).
  - `verify_hypothesis_inventory.py` → **IN SYNC H201**; `ruff` clean on the two changed files; tree clean before this edit.
  - No source/threshold/frozen-artifact/workflow/gate change this session; no marker/control commit counted as progress.
- NEW, HARD-EVIDENCED data defect (read-only; NOT applied): `scripts/probe_sec_13f_holdings.py:107` maps `"0001003283": "BlackRock Inc"`, but 0001003283 is **BlackRock Group LTD** (last 13F-HR **2000-01-26**, 79 filings, no later pages). The current BlackRock, Inc. 13F filer is **0002012383** ("BlackRock, Inc.", ticker BLK), latest 13F-HR **2026-11-13**. The map therefore drops BlackRock's recent 13F positions from any cross-section. This supersedes the prior handoff's "2017-02-10" (wrong; live data shows 2000-01-26).
- Why not applied: prior handoff explicitly deferred the map change ("do not change the map without maintainer direction"), and the free-data equity/fund cross-section program is CLOSED (H1–H201), so no current cross-section requires it. The exact fix is prepared for the next agent/maintainer if authorized.
- Precise next task (maintainer-gated per standing constraint): if authorized, change the map to `"0002012383": "BlackRock Inc"` (or add 2012383 and let it win) and add a static-fixture regression test (2012383 = "BlackRock, Inc." with recent 13F; 0001003283 must not be treated as current). Rerun focused 53 / broader 498 / inventory; commit only on explicit instruction. If not authorized, do not change the map; record the defect durably only. Do not guess a CIK — the evidence-backed value is 0002012383.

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