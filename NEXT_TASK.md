# Next Task

## AUTHORITATIVE STATUS — Cycle 489 (2026-11-29): program CLOSED; both items maintainer-blocked. No agent-executable work.

### This session's first-hand check (fresh evidence — supersedes the stale Cycle 488 "push local commit" claim)
- `git rev-parse HEAD` → `81e16a8`; `git fetch origin main` → exit 0; `git rev-list --left-right --count origin/main...HEAD` → `0  0`. **HEAD is IN SYNC with origin/main — there are NO local commits ahead.** The prior handoff's "local commit `7c9f0cf` is 1 ahead of origin/main, push it" claim is **FALSE and now corrected**: `7c9f0cf` is an ancestor of HEAD, and HEAD commit `81e16a8` *reverted* the in-tree `.github/workflows/gates.yml` change (the controller restores workflows from origin/main; the token lacks `workflows` scope). There is nothing to push.
- **Item 1 (maintainer-blocked, by design):** live `.github/workflows/gates.yml` is in the documented broken state. `python -m pytest -q tests/test_gates_workflow.py` → **7 failed** (the only red test file; by design per `AGENTS.md`). `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED** — `patches/0001-gates-workflow-contract-fix.patch` applies to a throwaway copy of the live gates.yml and resolves all 7 violations (7 failed → 7 passed); the worktree is untouched. The ONLY fix path is a maintainer applying that patch with `workflows`-scoped credentials and pushing `origin/main`.
- **Item 2 (maintainer-blocked):** `H202` absent from `HYPOTHESIS_SPEC.md` (max H-ID = H201; `AGENTS.md` marker H201). Next unused H-ID = H202 requires a maintainer-authorized paid/consensus data source (`NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319 — N-CEN flow evidenced a false premise, no free candidate remains).
- **Baseline otherwise healthy:** `python -m ruff check src tests run_*.py scripts` → All checks passed; `python -m ruff format --check …` → 407 files already formatted. No source, gate, runner, or frozen artifact changed this session. (The full ~4900-test suite exceeds a 600 s single-command timeout; it is not the deliverable and was not used as one.)

### Unresolved (maintainer action required — unchanged in substance, corrected in detail)
1. **Land the workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch` is verified to resolve all 7 `tests/test_gates_workflow.py` assertions. The agent cannot land it: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` from origin/main after every session and excludes those paths from staging; the repo-scoped GitHub App token has no `workflows` scope. Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`.
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier evidenced exhausted (Cycles 313/319; all sources probed incl. N-CEN false-premise resolution).

### Approaches already failed — do NOT repeat
- Re-running the full suite / coverage gate as the deliverable; appending "verified, nothing to do" blocks; adding guard tests; churning handoff docs — make-work / control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope; a committed workflow change does not persist to origin/main.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Removing the committed `.cache/data` reproducibility cache — intentional per `fetcher.py`; not pollution.
- Empty-message / control-marker-only commits — not project progress.
- Re-attempting the N-CEN "heavier multi-exhibit parser" (Cycle 319: false premise — no data exhibit, no flow field).
- **Acting on the stale "push local commit `7c9f0cf`" instruction (corrected this session) — there is no local commit ahead; `0 0` divergence.**

### Next task (one precise item)
Await maintainer action on the two blocked items above:
1. **If the workflow fix is to land:** maintainer applies `patches/0001-gates-workflow-contract-fix.patch` and pushes `origin/main` (requires `workflows` token scope). This flips `tests/test_gates_workflow.py` from 7 failed → 7 passed on the remote.
2. **If a paid/consensus source is authorized:** bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract), open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
3. **If neither is authorized:** free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards, do not re-probe data sources, do not fabricate H202, do not re-run the suite/coverage, do not make an empty/control-marker commit.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization (done this session: `0  0` — HEAD `81e16a8` in sync with origin/main; no new maintainer commits; patch still applies clean via the verify script).

(End)