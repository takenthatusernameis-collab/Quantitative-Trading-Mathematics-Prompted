# NEXT_TASK — Cycle 1305 (2026-12-31)

## What changed (this session)
- **Drafted the H202 pre-registration and data-access request** in `HYPOTHESIS_SPEC.md` (appended after H201). H202 = analyst estimate-revisions / earnings-estimate momentum cross-section, using a maintainer-authorized paid/consensus source (IBES/FactSet/Refinitiv — consensus not free).
- H202 is **NOT executed, NOT assigned, and the high-water mark remains H201.** No runner exists, no artifact exists, no H-ID bumped, `src/qtr`/gates/thresholds/frozen artifacts unchanged.
- The draft states: required paid/consensus source, exact fields/universe/sample, the standard 8 gates, pre-registered dates (2015-01-01 → 2026-11-25; Train → 2021-12-31; Val → 2023-12-31; Test protected → 2026-11-25, conditional on paid-source coverage), PIT timing (publication/as-of timestamp <= t, engine shift(1)), ablations/falsifiers, and what will be done only after approval.
- The free-data equity/fund cross-section program remains formally closed (Cycle 313/319); H202 is the single open item pending maintainer authorization.

## What was verified (this session, 2026-12-31)
- `python -m ruff check src tests run_*.py scripts` → all checks passed (436 files); `ruff format --check` → clean.
- `git apply --check patches/0001-gates-workflow-contract-fix.patch` → patch applies cleanly.
- `python scripts/verify_gates_workflow_patch.py` → **PATCH VERIFIED: 0 violations**; the patch resolves all 7 contract assertions, BUT the live `gates.yml` still fails all 7 (patch is NOT landed) → `CONTRACT NOT SATISFIED` until a maintainer lands it with workflows-scoped credentials.
- Focused H199/inventory tests (`test_diagnose_h199_feature_coverage.py`, `test_h199_correction_record.py`, `test_verify_hypothesis_inventory.py`) → 38 passed.
- Prior established (HANDOFF.md, re-verified this session): full suite excluding the agent-unreachable `tests/test_gates_workflow.py` → 5710 passed / 48 skipped / 0 failed at 100% coverage; cost model 209 passed; inventory IN SYNC (H201).

No agent-executable bounded task remains: the research program is closed (H1–H201 all rejected), H202 requires maintainer-authorized paid/consensus data, and the workflow patch landing is agent-unreachable (no `workflows` scope; `.github/workflows/**` restored from `origin/main` each session).

## What remains / do not repeat
- **Do not create the H202 runner, do not fetch paid data, do not execute H202, do not bump H201→H202, until maintainer authorization of a paid/consensus source is granted.**
- **Do not fabricate an H202 result or a free-data substitute.** The only genuinely-distinct repo-new mechanism remaining (analyst estimate revisions) requires paid consensus data; free sources are exhausted (Cycle 313/319; N-CEN is a false premise).
- Do not edit `.github/workflows/**` or `tests/test_gates_workflow.py`; the workflow patch is maintainer-managed.

## Next task (one precise assignment)
**Await maintainer authorization of a paid/consensus data source to open H202.**
- If authorized: execute H202 per the pre-registration in `HYPOTHESIS_SPEC.md` (create `run_nf_<date>_01_analyst_revisions.py`, fetch paid consensus estimates, build the PIT revisions panel, run + tests + lint, record verdict, then update spec/AGENTS/register and bump H201→H202 together).
- If not authorized: formally close the free-data equity/fund cross-section program and hand back with the H202 pre-registration (this `HYPOTHESIS_SPEC.md` draft) as the single open item.

Evidence: `HYPOTHESIS_SPEC.md` H202 draft section (appended after H201); `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319 (program closed, paid source required); `AGENTS.md` high-water H201, next unused H-ID H202.

---

## Current session confirmation (2026-12-31)
- Working tree clean (`git status --short` empty); branch up to date with `origin/main`.
- `python -m ruff check src tests run_*.py scripts` → All checks passed.
- `python -m pytest -q -W error tests/test_verify_hypothesis_inventory.py tests/test_diagnose_h199_feature_coverage.py tests/test_h199_correction_record.py` → 38 passed.
- No code, runner, artifact, gate, threshold, or frozen artifact was changed. Nothing agent-executable remains; confirming the previous agent's conclusion that the program is closed and H202 awaits maintainer authorization of a paid/consensus source.
