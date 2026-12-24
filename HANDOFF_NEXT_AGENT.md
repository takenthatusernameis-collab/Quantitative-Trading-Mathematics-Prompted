# Next Agent Task — 2026-12-24 (HEAD `2327694` == `origin/main`; clean at re-anchor; shallow single-commit re-import; STOP/close; workflow landing credential-blocked on any ref; no remote branch carries the patched gates.yml)

## CURRENT RE-ANCHOR — 2026-12-24 (HEAD `2327694`; supersedes stale headers above)

- Re-anchor first-hand: `git fetch origin main` → exit 0; `git rev-list --left-right --count origin/main...HEAD` → `0 0`; `git status --porcelain` empty; `git rev-parse --is-shallow-repository` → true. HEAD == origin/main == `2327694`. Project content for `src tests scripts run_*.py patches .github/workflows` is identical to Cycle 1020 (`676ca2b`/`f14c63f`) — `git diff --stat` 0 lines; the crypto-cost engine fix is durable in-tree (`src/qtr/backtest/engine.py:120/318/350/866`); `pytest -q -W error tests/test_cost_model.py` → **209 passed**.
- Fresh landing-kit verification at `2327694` (not ritual): patch applies clean; verifier → **PATCH VERIFIED / 0 violations** on the live unpatched gates.yml (blob `a8126b8`, sha256 `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9`); unpatched focused set → **931 passed / 7 failed** (3.37s) — exactly the 7 maintainer-gated assertions (2 ruff targets, 2 editable installs, 1 perf step, 2 path triggers). Throwaway worktree at `2327694` + patch, run from **inside** the worktree → **938 passed / 0 failed (4.26s)**, patched gates sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b` (blob `1b72c9b`), patched verifier → **CONTRACT SATISFIED**; `verify_hypothesis_inventory.py` → **IN SYNC (H201)**; `backtest_perf_regression_gate.py` → **PASSED** (0.632s < 5s, 10.7MB, 13668 trades); ruff check/format → clean (409 files).
- Blocker re-confirmed read-only: `gh auth status` → `github-actions[bot]`/`ghs_` App token only, no PAT/SSH/alternate; `gh api repos/:owner/:repo --jq .permissions` → `{"admin":false,"maintain":false,"pull":false,"push":false,"triage":false}` (push:false); `.../actions/permissions/workflow` → HTTP 403 "Resource not accessible by integration"; no open PR/issue; no remote landing branch carries the patched gates.yml (`found=0`); the checkpoint (`.github/scripts/kilo-controller.sh`) restores `.github/workflows/**` from origin/main and excludes it from staging. No push/commit attempted (deterministic blocker; five-consecutive-failure rule — not retried).
- No project/test/workflow/patch change; no commit; no push; no H202 fabrication; no exhausted-source re-probe; no full-suite re-run as ritual (patched **5714 passed / 51 skipped / 0 failed at 100.00% branch coverage** and unpatched **5707/7/51** transfer from content-identical prior tips). Only handoff docs updated (handoff, not project progress). Decision: **STOP/close.**

## Next Task (current — one precise item, maintainer-gated)

With a credential/App that has **push + contents + workflows** (or via the GitHub web UI on `main`), apply `patches/0001-gates-workflow-contract-fix.patch` (or copy only `.github/workflows/gates.yml`, sha256 `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`, blob `1b72c9b`) to `main` — do NOT merge/fast-forward `0f5297a` (off-main, no merge base, predates the engine fix) — then:
1. `python scripts/verify_gates_workflow_patch.py` → **CONTRACT SATISFIED / 0 violations**.
2. `python -m pytest -q -W error tests/test_gates_workflow.py` → **7 passed / 0 failed**.
3. Focused set → **938 passed / 0 failed** (run from inside the patched worktree/landed tree).
4. Confirm the Actions run is green.
5. Patched full suite already proven at current-tip content: **5714 passed / 51 skipped / 0 failed at 100.00% branch coverage** — do not re-run as ritual.
If a paid/consensus source is authorized instead → bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open H202 per `NEW_FAMILY_RESEARCH_REGISTER.md` (Cycle 319 N-CEN false premise stands). If neither → **STOP/close**; no guards, no re-probe, no H202 fabrication, no suite re-run on unchanged tree, no empty commit, no handoff-doc commit counted as project progress.

## Do NOT Repeat
- Any push attempt (push:false confirmed via both `gh` and the git credential this session).
- Committing/pushing the patch through the checkpoint.
- Editing `.github/workflows/**`, `tests/test_gates_workflow.py`, or `.github/scripts/kilo-controller.sh`.
- Re-implementing the engine fix (present in-tree at engine.py:120/318/350/866; `1f23615` commit absent but fix durable).
- Treating handoff-doc commits as project progress; fabricating H202; re-probing exhausted sources; re-running the patched full suite as ritual (fresh current-tip focused proof 938/0; full 5714/51/0 transfers from content-identical prior tips).
- Citing `1f23615`/`0f5297a`/`421b0c3`/`e896212`/`3a52347` as first-hand (absent from this shallow clone — verify the fix in-tree instead).
- Citing `0f5297a` as on main (it is NOT — off-main recovery branch; do not merge/ff it).
- Mistaking the throwaway patched-worktree verifier's "already satisfies" for evidence that live main is patched (live blob is `0ecc409...`).
- Cancelling the stale harness run `51604509482`; re-scanning for a landing branch beyond the `found=0` remote scan (none exists).

## Unresolved (maintainer action required — unchanged)
1. **Land the patch** with a `workflows`-scoped credential or via the web UI / external process outside the agent checkpoint. The checkpoint restores `.github/workflows/**` from origin/main and excludes them from staging, so any agent commit+push (main or branch) is reverted or 403-rejected. Land via web UI / external credential, then verifier → CONTRACT SATISFIED and focused gates test → 7 passed.
2. **Paid/consensus source authorization for H202:** pending maintainer. Free-data frontier exhausted (Cycles 313/319; N-CEN false premise Cycle 319). **Do NOT fabricate H202 or run another equity cross-section / discovery scan.**
