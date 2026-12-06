# Next Task

## AUTHORITATIVE STATUS — Cycle 558 (2026-12-06): program CLOSED; both items maintainer-blocked. No agent-executable research work.

This file consolidates the redundant per-cycle "nothing changed" blocks (Cycles 553–556)
into a single authoritative handoff. The repeated blocks added no information; this
supersedes them.

### Verified first-hand this session (Cycle 558, 2026-12-06) — not doc-trusted
- **Sanctioned single bounded check** (`git fetch origin main`):
  `git rev-list --left-right --count origin/main...HEAD` → `0  1` (**corrected** from the
  Cycle 557 `0  0` claim: local HEAD is **1 commit ahead** — the Cycle 557 docs commit
  `4b798de` is local-only and **unpushed**; origin/main itself has **0** new commits);
  `git status --porcelain` empty; `git log HEAD..origin/main` empty;
  `git diff HEAD origin/main -- .github/workflows/` empty → **no new maintainer commits,
  no authorization signal** (gates.yml unchanged, H-ID still H201).
- **Cheap deterministic invariants:** `python scripts/verify_hypothesis_inventory.py`
  → IN SYNC (H201 == H201), exit 0; `git apply --check
  patches/0001-gates-workflow-contract-fix.patch` → applies clean; `patches/` holds only
  that single maintainer-blocked patch; `python -m ruff check src tests run_*.py scripts`
  → All checks passed.
- No source/artifact/gate/research changed. Tree unchanged vs origin/main (only the
  unpushed local Cycle 557 docs commit differs).

### Unresolved (maintainer action required)
1. **Land the workflow contract fix** — `patches/0001-gates-workflow-contract-fix.patch`
   is verified to resolve all 7 `tests/test_gates_workflow.py` assertions. The agent cannot
   land it: `.github/scripts/kilo-controller.sh` restores `.github/workflows/**` from
   origin/main after every session and excludes those paths from staging; the repo-scoped
   GitHub App token has no `workflows` scope. Maintainer:
   `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`.
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data
   frontier evidenced exhausted (Cycles 313/319; all sources probed incl. N-CEN
   false-premise resolution). Next unused H-ID = H202 (requires a maintainer-authorized
   paid/consensus source).

### Approaches already failed — do NOT repeat
- Re-running the full suite / coverage gate as the deliverable; appending "verified,
  nothing to do" blocks; adding guard tests; churning handoff docs — make-work /
  control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the
  exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks
  `workflows` scope; a committed workflow change does not persist to origin/main.
- Re-declaring data sources "blocked" without a named-source probe (all probed).
- Removing the committed `.cache/data` reproducibility cache — intentional per
  `fetcher.py`; not pollution.
- Empty-message / control-marker-only commits — not project progress.
- Re-attempting the N-CEN "heavier multi-exhibit parser" (Cycle 319: false premise — no
  data exhibit, no flow field).
- Treating the 193 `ModuleNotFoundError` collection errors as a regression — they are
  missing deps; `pip install -r requirements.txt` first.

### Next task (one precise item)
Await maintainer action on the two blocked items above:
1. **If the workflow fix is to land:** maintainer applies
   `patches/0001-gates-workflow-contract-fix.patch` and pushes `origin/main` (requires
   `workflows` token scope). Flips `tests/test_gates_workflow.py` from 7 failed → 7 passed
   on the remote.
2. **If a paid/consensus source is authorized:** bump H-ID to H202 in `AGENTS.md` and
   `HYPOTHESIS_SPEC.md` (together per contract), open the new family per
   `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319, execute H202 on the paid source.
3. **If neither is authorized:** free-data research frontier evidenced exhausted; program
   remains closed. STOP — do not add guards, do not re-probe data sources, do not fabricate
   H202, do not make an empty/control-marker commit.

The only sanctioned verification is a single bounded `git fetch origin main` to check for
maintainer authorization. Re-confirmed this session (Cycle 558): `0  1` (origin/main has
**0** new commits; local HEAD 1 ahead with the unpushed Cycle 557 docs commit), clean tree,
no new remote commits — **no authorization signal**. Program remains closed; both items
still maintainer-blocked.

### Session summary (Cycle 558)
- What changed: corrected the Cycle 557 ahead/behind claim (`0 0` → `0 1`) and recorded
  the unpushed local docs commit in this file; no source/artifact/gate/research modified.
- What was actually verified (first-hand): no new maintainer commits / no authorization
  signal; inventory IN SYNC H201; patch applies clean; `ruff check` clean; workflows diff
  vs origin empty.
- What remains unresolved: both maintainer-blocked items (workflow fix landing; H202
  paid-source authorization). Local Cycle 557 docs commit `4b798de` is unpushed (origin/main
  unchanged).
- Approaches already failed: none re-attempted this session; see list above.
- One precise next task: await maintainer action on the two blocked items; STOP if neither
  authorized — do not add guards, re-probe sources, fabricate H202, re-run the full suite
  on an unchanged tree, or make an empty/control-marker commit.