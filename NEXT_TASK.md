# NEXT_TASK — Cycle 1305 (2026-12-31)

## What changed (this session)
- **Drafted the H202 pre-registration and data-access request** in `HYPOTHESIS_SPEC.md` (appended after H201). H202 = analyst estimate-revisions / earnings-estimate momentum cross-section, using a maintainer-authorized paid/consensus source (IBES/FactSet/Refinitiv — consensus not free).
- H202 is **NOT executed, NOT assigned, and the high-water mark remains H201.** No runner exists, no artifact exists, no H-ID bumped, `src/qtr`/gates/thresholds/frozen artifacts unchanged.
- The draft states: required paid/consensus source, exact fields/universe/sample, the standard 8 gates, pre-registered dates (2015-01-01 → 2026-11-25; Train → 2021-12-31; Val → 2023-12-31; Test protected → 2026-11-25, conditional on paid-source coverage), PIT timing (publication/as-of timestamp <= t, engine shift(1)), ablations/falsifiers, and what will be done only after approval.
- The free-data equity/fund cross-section program remains formally closed (Cycle 313/319); H202 is the single open item pending maintainer authorization.

## What was verified
- `HYPOTHESIS_SPEC.md` H201 section intact; appended H202 draft does not alter H200/H201/H199 verdicts or the high-water marker.
- No code runner created; no artifact written; no execution performed (per the assignment: do not execute H202 without authorization).

## What remains / do not repeat
- **Do not create the H202 runner, do not fetch paid data, do not execute H202, do not bump H201→H202, until maintainer authorization of a paid/consensus source is granted.**
- **Do not fabricate an H202 result or a free-data substitute.** The only genuinely-distinct repo-new mechanism remaining (analyst estimate revisions) requires paid consensus data; free sources are exhausted (Cycle 313/319; N-CEN is a false premise).
- Do not edit `.github/workflows/**` or `tests/test_gates_workflow.py`; the workflow patch is maintainer-managed.

## Next task (one precise assignment)
**Await maintainer authorization of a paid/consensus data source to open H202.**
- If authorized: execute H202 per the pre-registration in `HYPOTHESIS_SPEC.md` (create `run_nf_<date>_01_analyst_revisions.py`, fetch paid consensus estimates, build the PIT revisions panel, run + tests + lint, record verdict, then update spec/AGENTS/register and bump H201→H202 together).
- If not authorized: formally close the free-data equity/fund cross-section program and hand back with the H202 pre-registration (this `HYPOTHESIS_SPEC.md` draft) as the single open item.

Evidence: `HYPOTHESIS_SPEC.md` H202 draft section (appended after H201); `NEW_FAMILY_RESEARCH_REGISTER.md` Cycle 313/319 (program closed, paid source required); `AGENTS.md` high-water H201, next unused H-ID H202.
