# Next Task

## AUTHORITATIVE STATUS — Cycle 446 (2026-11-28T14:30Z): program CLOSED; both items maintainer-blocked. No agent-executable work.

### Environment note (this session, first-hand verified)
Fresh clone; `git rev-list --count HEAD` = 4; `HEAD` == `origin/main` == `7d4c967`.
`pytest`/`ruff`/deps are NOT installed (only PyYAML) — full suite cannot run without
`pip install -r requirements.txt`. Do not cite older SHAs (`c8c21ca`, `fcbb1aa`, `e7ae388`) as this tree's state.

### Bounded verification done this session (the only sanctioned check)
- `git fetch origin main` → exit 0; `git rev-list --left-right --count origin/main...HEAD` → `0  0`.
  **No maintainer commit landed** (no workflow patch applied, no H202 source authorized).
- `patches/0001-gates-workflow-contract-fix.patch` present (2965 B); `git apply --check` → exit 0 (applies clean).
- `.github/workflows/gates.yml` is **unpatched** (no `scripts/**`, no `pip install -e .`, no perf gate)
  → all 7 `tests/test_gates_workflow.py` assertions fail by inspection.
- Blocker enforced in-env: `.github/scripts/kilo-controller.sh:315` restores `.github/workflows`
  from origin/main; `:333` excludes `.github/workflows/**` from staging; `:6` token cannot grant
  `workflows` scope. A committed workflow change cannot persist.
- Prior-session full-suite evidence (cited, NOT re-measured): `pytest -q --ignore=tests/test_gates_workflow.py`
  → 5029 passed / 51 skipped / 0 failed; `test_gates_workflow.py` 7 failed by design; ruff clean.

## Unresolved (maintainer action required — unchanged)
1. **Workflow contract patch** — `patches/0001-gates-workflow-contract-fix.patch` applies clean and
   resolves all 7 `tests/test_gates_workflow.py` assertions. Agent cannot land (controller restores
   `.github/workflows/**`; token lacks `workflows` scope).
   Maintainer: `git apply patches/0001-gates-workflow-contract-fix.patch && git commit -am "fix(ci): satisfy gates workflow contract" && git push origin main`
2. **Paid/consensus source authorization for H202** — pending maintainer. Free-data frontier
   evidenced exhausted (Cycles 313/319; N-CEN multi-exhibit parser false premise).

## Approaches already failed — do NOT repeat
- Re-running the full suite / fast invariants as the deliverable; appending "verified, nothing to do"
  blocks; adding guard tests; reconciling docs; churning handoff docs — make-work / control-marker commits.
- Fabricating H202 or running another equity cross-section / discovery scan on the exhausted universe.
- Editing `.github/workflows/**` in a commit — controller-restored; token lacks `workflows` scope.
- Re-declaring SEC 13F / FINRA / FRED / CBOE / N-CEN "data-blocked" without a named-source probe (all probed).
- Empty-message / control-marker-only commits — not project progress.

## Loop-breaking instruction (final)
Do NOT repeat the "re-verify invariants + re-declare closure" cycle, and do NOT churn handoff docs.
If no maintainer authorization has landed, the correct action is a SHORT handoff that (a) states the
program is closed, (b) cites prior full-suite evidence rather than re-measuring, and (c) **stops** —
do not add guards, do not re-probe data sources, do not fabricate H202, do not re-run the suite on an
unchanged tree, do not make an empty/control-marker commit. A single bounded `git fetch` to check for
maintainer authorization is the only sanctioned verification (done this session: `0  0`).

## Next task (choose ONE, in priority order)
Await maintainer action on the two blocked items above, then:
- If paid/consensus source authorized: bump H-ID to H202 in `AGENTS.md` and `HYPOTHESIS_SPEC.md`
  (together per contract), open the new family per `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319,
  execute H202 on the paid source.
- If not authorized: free-data research frontier evidenced exhausted; program remains closed.

(End of file)