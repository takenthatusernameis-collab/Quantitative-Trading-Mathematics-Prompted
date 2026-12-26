# NEXT_TASK.md — state at HEAD `17523a3` (2026-12-26; == `origin/main`); working tree has the full-38 13F regression + rate-limit fix (uncommitted) and updated handoff docs

## What changed this session

- Previous agent's assigned task is DONE: the 13F probe enhancement is committed in `7195a33`, and its tri-state diagnostic fix is committed in `1a75876` (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`, 211 insertions / 46 deletions; empty commit message but substantive, not marker-only).
- Cycle 1105: the 13F custom User-Agent forwarding defect is now FIXED AND COMMITTED in `9410b06` (HEAD, == `origin/main`), together with handoff updates. `fetch_13f_holdings_table_with_format(..., user_agent=...)` now threads a custom User-Agent through `_http_get` (falling back to `qtr.data.insider.user_agent`), `_load_filing_documents`, and the information-table requests; docstrings updated. Two new tests (custom UA forwarding, default fallback) and five `_http_get` fakes updated. This commit was pushed by the harness with an empty commit message; its content is correct, but the handoff text inside it still described the fix as "uncommitted" — that is corrected by this handoff.
- No source/threshold/frozen-artifact/workflow changes this cycle beyond that fix; H-ID still **H201**; H202 not fabricated; free-data equity/fund cross-section program CLOSED (Cycle 313; H1–H201 exhausted).
- Cycle 1106: prior assignment re-verified complete at committed HEAD `75fcf4c` (harness docs-only commit on top of `9410b06`; source == `9410b06`). Fresh checks: gates unpatched **7 failed / 0 passed** (the "16 passed" figure was stale; corrected in Cycle 1108); 13F + CIK-map **49 passed**; broader probe/schema/inventory set **498 passed**; inventory **IN SYNC H201**; patch verifier **PATCH VERIFIED**; ruff clean (410 files); tree clean and == `origin/main`. No non-gated implementation work remains; only these handoff documents were edited (docs-only, uncommitted).
- Cycle 1112: executed the prior agent's outstanding full-38-CIK 13F verification task and fixed a real rate-limit blocker. Full live regression: **38/38 CIKs, 0 missing submissions/errors, 1,486 filings, 1,024 filings with positions, 6,080,327 positions extracted, 462 zero-position filings — 462 text-only, 0 `xml_unusable`, 0 `unavailable`**; **no current filer (last report >= 2024-01-01) has zero positions**. Six zero-position CIKs are historical/non-equity (State Farm, Manulife, Great-West, Credit Suisse, Onex, Charles Schwab). Artifact: gitignored `.cache/13f_full38_20261226_144003/` (`coverage.json` + `batch_1..5.json` + `verification.md`); kept out of the audited `.experiments/nf_runs` inventory (131 dirs).
- Defect found: the first full attempt hit SEC HTTP 429 after ~196 filings and marked 192/196 filings `unavailable` (false regression). `scripts/probe_sec_13f_holdings.py::_http_get` now throttles to 0.12s (~8.3 req/s, under EDGAR's 10/s) and retries 429/500/502/503/504 up to 3x with exponential backoff or numeric `Retry-After`; other errors propagate. Added 4 tests (429 retry, 404 no-retry, bounded-exhaustion, request spacing). Focused **53 passed / 0 failed** (was 49); broader probe/schema/inventory/contract set **551 passed / 0 failed**; ruff clean on both changed files. No `src/qtr`, threshold, frozen artifact, workflow, or gate change.
- CIK-map caveat: `0001003283` resolves to **BlackRock Group LTD**, not "BlackRock Inc"; its last 13F-HR is 2017-02-10 (report 2016-12-31) and it files `13F-NT` (excluded). The map label is stale; the current BlackRock 13F filer may be a different CIK. The parser is not at fault (16 filings/198,686 positions through 2016). Review with the maintainer if a current BlackRock cross-section is required.
- No commit was made (standing rule: commit only when the maintainer explicitly asks). Working tree has the script/test diff + the new artifact + these handoff docs. Full suite excluding the maintainer-gated `tests/test_gates_workflow.py` → **5746 passed / 48 skipped / 0 failed** (9:12), after moving the new artifact out of the audited `.experiments/nf_runs` inventory (which expects 131 dirs) into gitignored `.cache/13f_full38_20261226_144003/`; the first full-suite run with the artifact present had 5744 passed / 48 skipped / 2 failed, both solely the un-audited directory. Focused 53 and broader 551 also pass.

## What was verified first-hand (this session, at `9410b06`)

- `pytest -q -W error tests/test_probe_sec_13f_holdings.py tests/test_rebuild_13f_cik_map.py` → **49 passed / 0 failed**.
- Broader probe/integration/schema/inventory set (`test_probe_script_coverage`, `test_script_test_coverage`, `test_experiment_artifact_schema`, `test_verify_hypothesis_inventory`, `test_probe_report_schema`, `test_verify_gates_workflow_patch`, `test_runner_import_contract`) → **498 passed / 0 failed**.
- Full suite excluding maintainer-gated `tests/test_gates_workflow.py` → **5742 passed / 48 skipped / 0 failed** (7:56).
- `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201** (documented max 201; recorded high-water mark 201; README H-range H201).
- `python -m ruff check` / `ruff format --check` on the two changed files → clean (repo-wide was already clean).
- `git status --short` → only `HANDOFF_NEXT_SESSION.md` and `NEXT_TASK.md` modified (these handoff docs, uncommitted by the no-commit rule); source tree clean. `git rev-parse HEAD origin/main` → both `9410b063bbb8b17d9d936091836fdd37b4918d93`.
- Unpatched `pytest -q -W error tests/test_gates_workflow.py` → **7 failed / 0 passed** (7 tests, all `gates.yml` content; the "16 passed" figure in earlier entries was stale).
- Patch `patches/0001-gates-workflow-contract-fix.patch` verified applyable and sufficient in a temp worktree at `3a9cc8a` and re-verified at `9410b06` this session: apply → `pytest -q -W error tests/test_gates_workflow.py tests/test_verify_gates_workflow_patch.py` → **26 passed / 0 failed**; patched `gates.yml` sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b` (matches recorded value). Worktree removed; main tree untouched.
- `git fetch origin main` → `0  0` (local HEAD == origin/main).

## What remains unresolved

- The full-38 13F rate-limit fix, its 4 tests, and the new artifact are **uncommitted** (standing no-commit rule). The artifact lives in gitignored `.cache/13f_full38_20261226_144003/` so the audited `.experiments/nf_runs` inventory stays at 131 dirs; full suite excluding the maintainer-gated `tests/test_gates_workflow.py` → **5746 passed / 48 skipped / 0 failed**.
- Maintainer-gated only: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials / web UI outside the checkpoint (clears the 7 `tests/test_gates_workflow.py` assertions); (b) H202 paid/consensus data-source authorization for a new strategy family.
- CIK-map `0001003283` label/entity mismatch (BlackRock Group LTD, last 13F 2017) is unaddressed; the current BlackRock 13F filer may be a different CIK.
- Note: `9410b06` was pushed with an empty commit message (harness auto-commit). Its content is correct; the stale "uncommitted" handoff text is superseded by this file.

## Cycle 1108 (2026-12-26) — re-verified at committed HEAD `eac5744` (docs-only commit on top of `2419a9f`)

- No new assignment landed and no maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `eac5744`). The prior 13F task remains complete and pushed (`1a75876` tri-state, `9410b06` custom-User-Agent forwarding, plus harness docs-only commits `75fcf4c`, `2419a9f`, `eac5744`). Source tree == `9410b06`; `eac5744` touches only `HANDOFF_NEXT_SESSION.md` and `NEXT_TASK.md`.
- Fresh first-hand at `eac5744`:
  - focused 13F + CIK-map → **49 passed / 0 failed** (0.72s).
  - broader probe/integration/schema/inventory set → **498 passed / 0 failed** (2.14s).
  - patched gates + patch-verifier in a temp worktree → **26 passed / 0 failed**; patched `test_gates_workflow.py` alone → **7 passed**.
  - unpatched `tests/test_gates_workflow.py` alone → **7 failed / 0 passed** (7 tests, all `gates.yml` content); unpatched combined with `test_verify_gates_workflow_patch.py` → **7 failed / 19 passed** (the verifier file has 19 tests).
  - `patches/0001-gates-workflow-contract-fix.patch` applies clean (`git apply --check`) and is sufficient: 10 insertions / 2 deletions on `.github/workflows/gates.yml`; live `gates.yml` sha256 `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` (pre-fix, unchanged); patched sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b` (matches the value recorded in prior handoffs).
  - `python scripts/verify_hypothesis_inventory.py` → **IN SYNC H201** (recorded high-water 201 == README H201).
  - `ruff check` / `ruff format --check` repo-wide → clean (410 files).
  - `git status --short` → clean before this handoff edit; this session's temp worktrees pruned (three pre-existing `/tmp` verification worktrees remain registered but are outside the repo and harmless); `git rev-parse HEAD origin/main` → both `eac5744`.
- **Correction to prior handoff counts:** the "7 failed / 16 passed" and "expect 23 passed" figures were stale/incorrect. `tests/test_gates_workflow.py` has 7 tests (all currently failing on `gates.yml` content); `test_verify_gates_workflow_patch.py` has 19. Use the counts above. This does not change the verdict: the only failures are the maintainer-gated `gates.yml` content.
- No source, runner, gate, threshold, or frozen-artifact changes; no marker/control commit counted as progress. No implementation work is possible this cycle without maintainer action (see blockers).

## Cycle 1109 (2026-12-26) — re-verified at committed HEAD `1285601` (== `origin/main`)

- No new assignment landed; no maintainer commit arrived (`git fetch origin main` → up to date; HEAD == `origin/main` == `1285601`). Source tree clean; HEAD docs-only commits touch only `HANDOFF_NEXT_SESSION.md` and `NEXT_TASK.md`.
- Fresh first-hand re-verification:
  - `git rev-parse HEAD origin/main` → both `1285601f0544096ff33b26226217d7d6269e9a6b`.
  - `sha256sum .github/workflows/gates.yml` → `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` (unpatched, unchanged).
  - `python -m pytest -q -W error tests/test_gates_workflow.py` → **7 failed / 0 passed** (all 7 `gates.yml` content assertions).
  - `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED**: patch applies cleanly to live gates.yml (blob a8126b8) and resolves all 7 violations; patched sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`; maintainer must land it with workflows-scoped credentials (agent cannot — no `workflows` permission; controller restores workflows from origin/main).
- No implementation work is possible this cycle without maintainer action (see blockers).

## Do NOT Repeat

- Do not re-commit the tri-state probe fix (already in `1a75876`) or the User-Agent fix (already in `9410b06`); both are pushed. Do not commit the new throttle/retry fix unless the maintainer explicitly asks.
- Do not re-run the full 38-CIK probe without the new `_http_get` throttle/retry: it hits HTTP 429 after ~196 filings and marks most filings `unavailable` (a false regression). If re-running, use the fixed script or bounded batches.
- Do not revert the throttle/retry or remove the 4 new tests; the live full 38-CIK regression (38/38, 0 unavailable, 462/462 text-only zeros) is the evidence.
- Do not re-declare PIT shares / broad universe as blocked (Cycle 272 correction). Do not run another equity cross-section or re-probe exhausted sources; do not retry the blocked workflows push; do not re-run the full suite unchanged (after committing the fix, run the full suite excluding `tests/test_gates_workflow.py` as verification and record actual counts).

## Precise next task for the next agent

1. If a commit is authorized: commit the two-file diff (`scripts/probe_sec_13f_holdings.py` + `tests/test_probe_sec_13f_holdings.py`, e.g. `fix(13f): throttle and retry SEC 429/5xx in full probe`), re-run the focused 53 and the broader 551, then run the full suite excluding `tests/test_gates_workflow.py` (baseline now 5746 passed / 48 skipped / 0 failed) and record actual counts. Update this file and `HANDOFF_NEXT_SESSION.md` with the commit and counts.
2. If no commit is authorized: preserve the working-tree diff exactly (script + tests + artifact + handoff docs); start with `git diff` and the focused 53, not a re-litigation.
3. Review the `0001003283` CIK-map label/entity (BlackRock Group LTD, last 13F 2017-02-10) only if a current BlackRock filing/cross-section is required; do not change the map without the maintainer's direction.
4. Maintainer-gated items remain: (a) landing `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials (live `gates.yml` sha256 `0ecc409b…` → patched `62bd6f94…363b`; then `tests/test_gates_workflow.py` should be 7 passed and the patch-verifier 26 passed); (b) H202 paid/consensus authorization. If either lands, act on it and record the result.

(End of file)