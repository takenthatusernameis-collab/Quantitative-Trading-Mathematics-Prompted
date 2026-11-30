# Next Task

## AUTHORITATIVE STATUS — Cycle 491 (2026-11-30): program CLOSED; both items maintainer-blocked. No agent-executable work.

### This session's first-hand check (fresh evidence, this environment)
- **Git reality correction:** the prior handoff cited HEAD `bae350b` with full history. That object **does not exist here** (`git cat-file -t bae350b` → not a valid object). This environment is a **single orphan commit `b50252b`** (empty message, authored by the kilo controller's `git commit --allow-empty-message -m ""` checkpoint; adds `.cache/data/*.parquet` + meta). `git rev-list --left-right --count origin/main...HEAD` → `0  0` (HEAD in sync with origin/main; no local commits ahead). Do not trust any pre-b50252b history claims.
- **Dev deps installed this session** (were absent): `pytest 9.2.0`, `ruff 0.17.6` (pip, user site). This unblocks real lint/test verification in-environment.
- **Item 1 (maintainer-blocked, by design):** `python -m pytest -q tests/test_gates_workflow.py` → **7 failed** (the only red test file; by design per `AGENTS.md`). `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED** — `patches/0001-gates-workflow-contract-fix.patch` applies to a throwaway copy of the live gates.yml and resolves all 7 violations; the worktree is untouched. The ONLY fix path is a maintainer applying that patch with `workflows`-scoped credentials and pushing `origin/main`.
- **Item 2 (maintainer-blocked):** `H202` absent from `HYPOTHESIS_SPEC.md` (max H-ID = H201; `AGENTS.md` marker H201). Next unused H-ID = H202 requires a maintainer-authorized paid/consensus data source (`NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319 — N-CEN flow evidenced a false premise, no free candidate remains).
- **Baseline otherwise healthy (verified this session):** `python -m ruff check src tests run_*.py scripts` → All checks passed; `python -m ruff format --check …` → 407 files already formatted. No source, gate, runner, or frozen artifact changed this session.

### Unresolved (maintainer action required)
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

### Next task (one precise item)
Await maintainer action on the two blocked items above:
1. **If the workflow fix is to land:** maintainer applies `patches/0001-gates-workflow-contract-fix.patch` and pushes `origin/main` (requires `workflows` token scope). This flips `tests/test_gates_workflow.py` from 7 failed → 7 passed on the remote.
2. **If a paid/consensus source is authorized:** bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md` (together per contract), open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
3. **If neither is authorized:** free-data research frontier evidenced exhausted; program remains closed. STOP — do not add guards, do not re-probe data sources, do not fabricate H202, do not re-run the suite/coverage, do not make an empty/control-marker commit.

The only sanctioned verification is a single bounded `git fetch origin main` to check for maintainer authorization (done this session: `0  0` — HEAD `b50252b` in sync with origin/main; no new maintainer commits; patch still applies clean via the verify script).

(End)