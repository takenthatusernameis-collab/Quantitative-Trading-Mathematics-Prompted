# NEXT_TASK.md — session handoff (Cycle 841, 2026-12-22)

## State
- HEAD `537b641166d75bd5cebfa0587de91301c1fcaa7f` == `origin/main`; tree clean; `git diff origin/main HEAD` empty for `src tests .github/workflows patches scripts run_*.py` (project content content-identical to prior verified chain).
- Research program formally CLOSED (Cycle 313): H1–H201 exhausted/rejected (H189 data-blocked); H-ID H201; `python scripts/verify_hypothesis_inventory.py` → IN SYNC; `config.yaml` → `{}`; H202 count in `HYPOTHESIS_SPEC.md` = **0** (requires maintainer-authorized paid/consensus data source).
- No open PRs/issues (`gh pr list` / `gh issue list` → empty).
- This agent is **without `workflows` scope**: `gh auth status` → `github-actions[bot]` only (GH_TOKEN), no PAT; `gh api /repos/takenthatusernameis-collab/Quantitative-Trading-Mathematics-Prompted/actions/permissions/workflow` → **HTTP 403 "Resource not accessible by integration"**. Patch is **unlandable by this agent**, not merely unlanded.

## What was verified this session (fresh first-hand at `537b641`)
- `git apply --check patches/0001-gates-workflow-contract-fix.patch` → clean; `git apply --stat` → only `.github/workflows/gates.yml` (10 insertions, 2 deletions).
- `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED**: live `gates.yml` (blob `a8126b842f3def478b865511d7a9834808a86967`) has **7 live violations**; patch resolves all 7.
- `python -m pytest -q -W error tests/test_gates_workflow.py` → **7 failed** (exactly the maintainer-blocked contract assertions: `scripts/**` push/PR path triggers ×2, ruff `scripts/**` targets ×2, editable install ×2, perf-regression step ×1; every failure reads a string out of `.github/workflows/gates.yml`).
- `python -m ruff check src tests run_*.py scripts` → All checks passed; `ruff format --check` → clean.
- ruff/yaml/pytest installed; yfinance/coverage not installed (full suite not re-run as ritual; baselines transfer from prior content-identical commits: unpatched **5680/48/7**, patched **5687/48/0 @ 100%**; focused patched **23/23**).

## What changed
- Nothing in project code/tests/runners/workflow. Handoff metadata only (this doc, uncommitted; harness snapshot captures the working tree). No control-marker commits; no fabricated H202; no re-probes of exhausted sources; no retry of the rejected workflow push; no edit to `.github/workflows/**` or the contract test.

## What remains unresolved
- The only open item: maintainer/next agent **with `workflows`-scoped credentials** lands `patches/0001-gates-workflow-contract-fix.patch` at current HEAD `537b641`:
  `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`
  (clean apply, scope-limited to `gates.yml`; patched focused 23/23 and full suite 5687/48/0 @ 100% verified at content-identical commits).
- Then run `python -m pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) and the full suite `python -m pytest -q -W error --cov=qtr --cov-branch --cov-report=term-missing` (expect canonical **5687 passed / 48 skipped / 0 failed at 100.00%**; unpatched **5680/48/7**; excluding blocked file **5678/50/0**).
- If `origin/main` moves non-zero, verify which blocked item landed first. If a paid/consensus source is authorized → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open H202 per `NEW_FAMILY_RESEARCH_REGISTER.md`. If neither → program remains CLOSED and STOP/close.

## Approaches already failed / do NOT repeat
- Re-anchor/verify loop absent a trigger: no trigger fired (HEAD advanced only by doc-only harness snapshot; gates.yml still pre-fix blob `a8126b8…`). Do not re-run.
- Full suite or focused gate as ritual on the unchanged tree (authoritative baselines stand).
- Re-probing exhausted sources; fabricating H202; editing `.github/workflows/**` or the contract test; retrying the rejected workflow push; control-marker commits.

## One precise next task
The maintainer/next agent with `workflows`-scoped credentials lands the patch (above), then runs the contract test + full suite. An agent without `workflows` scope must not attempt the landing: report the HTTP 403 blocker and close. Triggers to resume: (a) `origin/main` moves with the workflow patch landed; (b) paid/consensus source authorized; (c) genuinely distinct, repo-new, free-data-feasible mechanism authorized → open per the register, not a re-test of H187–H201.
