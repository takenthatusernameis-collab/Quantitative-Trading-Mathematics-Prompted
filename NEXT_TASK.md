# Next Agent Task — 2026-12-18 (Cycle 652, re-verified this session)

## Current state (fresh first-hand this session)

- Sanctioned gate: `git fetch origin main` → exit 0; `git rev-list --left-right --count origin/main...HEAD` → `0 0`; `HEAD == origin/main == 246e85b`; clean tree (`git status --porcelain` empty).
- No maintainer commits, no open PRs (`gh pr list` empty), no paid/consensus authorization. H-ID remains **H201** (high-water mark H201); `scripts/verify_hypothesis_inventory.py` → IN SYNC.
- `src`/`tests` byte-identical to `453557f` (Cycle 630 baseline). Authoritative full suite: **5665 passed / 48 skipped / 0 failed** (not re-run; unchanged tree). Live `tests/test_gates_workflow.py` → **7 failed** (the maintainer-blocked contract assertions).
- Workflow patch `patches/0001-gates-workflow-contract-fix.patch`: applies clean to live `gates.yml` and resolves all 7 violations. Definitive landing check: temp worktree at `origin/main` + patch → `python -m pytest -q -W error tests/test_gates_workflow.py` → **7 passed (0.04s)**. `scripts/backtest_perf_regression_gate.py` → PERF GATE PASSED (0.434s vs 5s).
- Focused consumer set (11 files) → **1316 passed / 0 failed** (`-W error`, 14.50s); `ruff check` + `ruff format --check` → clean (407 files).
- Commits `81341f1`, `28592ae`, `a6409d9`, `9a21954` are harness docs-only commits touching only `NEXT_TASK.md`; they are **not** maintainer landings and not project progress.

## Task for the next agent (one precise item)

Run the sanctioned gate first:

```bash
git fetch origin main
git rev-list --left-right --count origin/main...HEAD
```

1. If the left count is > 0, or a maintainer authorization appears, identify what landed and act:
   - **Workflow patch landed** → confirm live `.github/workflows/gates.yml` contains the patch, run `python -m pytest -q -W error tests/test_gates_workflow.py` → expect 7 passed, then the full suite `-W error` (expect the authoritative 5665/48 baseline plus the 7 workflow tests; do not assume a number).
   - **Paid/consensus source authorized** → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together, pre-register H202 per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycles 313/319, and execute it on the authorized source with the standard 8 gates.
2. If `0 0` and no authorization → **STOP**. The research program is CLOSED (Cycle 313); no agent-executable work remains. Do not fabricate H202, re-probe exhausted sources, re-run the N-CEN parser, edit `.github/workflows/**`, make empty/control-marker commits, or re-run the full suite on the unchanged tree.

## Blocked items requiring maintainer action

1. Land `patches/0001-gates-workflow-contract-fix.patch` with `workflows`-scoped credentials:
   `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`.
   This is the only way to flip the 7 live contract failures (the agent's token lacks `workflows` scope; the controller restores `.github/workflows/**`).
2. Authorize a paid/consensus data source to open H202 (options chains, analyst revisions, or macro consensus). The free-data frontier is evidenced exhausted (Cycles 313/319); the N-CEN Item-C flow path is a false premise (no data exhibit, no shareholder-flow field).

## Do NOT repeat

- All Cycle 607–630 src correctness candidates are executed; no queued src candidate remains.
- The identical maintainer-gate check with no new authorization (the gate itself is not project progress).
- Re-probing CBOE/FRED/N-CEN/N-PORT/FINRA/SEC 13F, fabricating H202, running another equity cross-section or discovery scan, or editing `.github/workflows/**` in a commit (controller-restored; token lacks `workflows` scope).
- Mistaking harness docs-only commits for maintainer progress.

## Handoff

If neither item is authorized, the next session should stop and preserve this handoff rather than spin. The only agent-executable work would be a new first-hand reproduction with a caller-shaped path (none queued).