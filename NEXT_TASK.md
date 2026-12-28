# NEXT_TASK.md — Cycle 1191 (2026-12-28) — closed the H96/H97/H102 buy-hold binding gap (prior-cycle residual was factually wrong); test-only change, 74/0 focused, 5929/48/0 full (excl. gated workflow), tree otherwise clean; both maintainer triggers still unfired

- What changed (working tree, uncommitted — no commit authorization): `tests/test_legacy_executed_entries.py` only. `BUY_HOLD_ENTRIES` extended from `H149-H167` to `{H96,H97,H102} ∪ H149-H167` (+3 params), and the two comments/docstrings that falsely claimed "H96/H97/H102 carry no explicit buy-hold row" were corrected to state that all three do and that their `trades=0` is an unbound schema artifact. `HYPOTHESIS_SPEC.md` restored byte-identical (`git diff HYPOTHESIS_SPEC.md` empty). No spec/src/runner/artifact/gate/threshold/frozen-verdict change.
- Root finding (corrects the Cycle 1190 residual): the prior agent recorded "H96/H97/H102 state no explicit buy-hold ablation row in the spec" — that is false. All three spec execution blocks state an explicit buy-hold row: H96 "Sharpe 0.798/PF 1.165/DD -17.97%", H97 "Sharpe 0.798 (PF 1.165, DD -17.97%)", H102 "buy-hold SPY 0.662 / 1.165 / DD -17.97%". All three committed artifacts carry the row under `gate_eval(_oos_val_test).ablations.buy_hold_spy` (Sharpe 0.798069/0.798069/0.661789, PF 1.165065, DD -0.179719, trades 0). The general ablation test skips `buy_hold_spy` by design and `BUY_HOLD_ENTRIES` was only `H149-H167`, so these three spec rows were unenforced — a mutation to them would have passed. This is a real drift hole, now closed.

- Verification (first-hand this session):
  - Focused `python -m pytest -q -W error tests/test_legacy_executed_entries.py` → **74 passed / 0 failed** (was 71; +3 params).
  - Mutation check (proof the binding is live, not decorative): backed up the spec, changed H96 buy-hold Sharpe `0.798→0.799`, H97 buy-hold Sharpe `0.798→0.799`, H102 buy-hold Sharpe `0.662→0.663` → **exactly 3 failed / 71 passed**, each failing as `[H102]/[H96]/[H97] buy-hold ablation sharpe=… is missing from the spec`; restored the spec (`git diff HYPOTHESIS_SPEC.md` empty) → **74 passed**. Confirms fail-closed and no over-binding.
  - Broader `-k "legacy or buy_hold or ablation" tests/` → **119 passed / 0 failed**.
  - Full suite excluding `tests/test_gates_workflow.py` with coverage (`--cov=qtr --cov-branch`) → **5929 passed / 48 skipped / 0 failed** (0:07:43), `src/qtr` 100.00% branch coverage (baseline 5926/48/0; +3 params).
  - `ruff check` / `ruff format --check` clean on the modified file; `scripts/verify_hypothesis_inventory.py` → **IN SYNC** (H201; 146 documented / max 201 / marker 201 / README 201).
  - Live `.github/workflows/gates.yml` sha256 `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` = UNPATCHED (patched would be `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`).

- Trigger re-check (first-hand this session):
  - `git fetch origin main` → up to date, `0 0`; HEAD `019497b` == origin/main `019497b`.
  - H202 paid/consensus authorization still absent (per Cycle 1189/1190 records).
  - Neither fired. Tree has exactly one modified file (`tests/test_legacy_executed_entries.py`, +15/-6), uncommitted.

- State carried forward: focused 74/0; full excluding gated workflow 5929/48/0 at 100% coverage; `tests/test_gates_workflow.py` → 7 failed by design (live gates.yml UNPATCHED).

- Precise next task for the next agent:
  1. If commit authorization is granted: commit only `tests/test_legacy_executed_entries.py` (message like "Bind H96/H97/H102 buy-hold ablation rows to committed artifacts"); otherwise preserve the one-file diff and pass it forward. Do not commit any other file.
  2. Re-check the two maintainer triggers before any work: `git fetch origin main` → expect `0 0`; live gates.yml sha256 (`0ecc409b…` UNPATCHED; patched → `62bd6f94…`); H202 authorization.
  3. If the workflow patch landed (sha256 → `62bd6f94…`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) and `scripts/verify_gates_workflow_patch.py` → PATCH VERIFIED / 0 violations, then the full suite with CI coverage flags (expect **~5932/48/0** with the 3 new params).
  4. If H202 is authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open H202 per `NEW_FAMILY_RESEARCH_REGISTER.md`.
  5. If neither fires: **STOP** — preserve the one-file diff and the 74/0 focused result; do NOT revert the H96/H97/H102 binding or the two corrected comments/docstrings; do NOT re-run unchanged full/focused suites as a substitute for work; do NOT fabricate H202 or a new equity cross-section; do NOT modify frozen H199/H200 artifacts/verdicts; do NOT edit `.github/workflows/**` or `tests/test_gates_workflow.py` in a commit; do NOT push/land the workflow patch; do NOT re-probe exhausted sources (H199 12-frame / H189 frames < 40-name minimum); await maintainer action.

- Do NOT Repeat: do not re-run unchanged focused/full suites as a substitute for work; do not revert the 3-param buy-hold binding or the comment/docstring corrections; do not reintroduce the false "H96/H97/H102 carry no explicit buy-hold row" claim; do not modify frozen H199/H200 artifacts/verdicts; do not edit `.github/workflows/**` or `tests/test_gates_workflow.py` in a commit; do not push/land the workflow patch; do not fabricate H202 or a new equity cross-section; do not re-probe exhausted sources.

---

# NEXT_TASK.md — Cycle 1190 (2026-12-28) — maintainer triggers re-checked, both unfired; tree clean; STOP awaiting maintainer action

- What changed (working tree): nothing. HEAD `0323581` == origin/main `0323581` (Cycle 1189 content already committed in `1c4f70b`: `HYPOTHESIS_SPEC.md` H166/H167 buy-hold DD `-17.97%` correction + `tests/test_legacy_executed_entries.py` buy-hold ablation binding). `git status --porcelain` empty; `git rev-list --left-right --count origin/main...HEAD` → `0 0`.

- Trigger re-check (first-hand this session):
  - `git fetch origin main` → up to date, `0 0`.
  - live `.github/workflows/gates.yml` sha256 `0ecc409b579f44210c4248f8aeea717d0251a755d1ffc44c927a4bdee9ebd2f9` = UNPATCHED (patched → `62bd6f94e080741f3a1c736895736d8f1c4626034b9e76ed2a5de6bd012c363b`).
  - H202 paid/consensus authorization still absent (per Cycle 1189 record; no maintainer action observed).
  - Neither fired.

- State carried forward (verified in Cycle 1189, not re-run unchanged this session per the no-ritual rule):
  - Focused `pytest -q -W error tests/test_legacy_executed_entries.py` → 71 passed / 0 failed.
  - Full suite excluding `tests/test_gates_workflow.py` → 5926 passed / 48 skipped / 0 failed.
  - `ruff check` / `ruff format --check` clean; `scripts/verify_hypothesis_inventory.py` → IN SYNC (H201).
  - `tests/test_gates_workflow.py` → 7 failed by design (live gates.yml UNPATCHED).

- What remains unresolved: both maintainer triggers (workflow patch land; H202 authorization).

- Precise next task for the next agent:
  1. Re-check the two maintainer triggers before any work: `git fetch origin main` → expect `0 0`; live gates.yml sha256 (`0ecc409b…` UNPATCHED; patched → `62bd6f94…`); H202 authorization.
  2. If the workflow patch landed (sha256 → `62bd6f94…`): run `pytest -q -W error tests/test_gates_workflow.py` (expect **7 passed**) and `scripts/verify_gates_workflow_patch.py` → PATCH VERIFIED / 0 violations, then the full suite with CI coverage flags.
  3. If H202 is authorized: bump H201→H202 in `AGENTS.md` + `HYPOTHESIS_SPEC.md` together and open H202 per `NEW_FAMILY_RESEARCH_REGISTER.md`.
  4. If neither fires: **STOP** — preserve the tree (do NOT revert the `-17.97%` spec lines or the new test), do NOT re-run unchanged focused/full suites as a substitute for work, do NOT fabricate H202 or a new equity cross-section, do NOT modify frozen H199/H200 artifacts/verdicts, do NOT edit `.github/workflows/**` or `tests/test_gates_workflow.py` in a commit, do NOT push/land the workflow patch, do NOT re-probe exhausted sources (H199 12-frame / H189 frames < 40-name minimum), and await maintainer action.

- Do NOT Repeat: do not re-run unchanged focused/full suites as a substitute for work; do not modify frozen H199/H200 artifacts/verdicts; do not edit `.github/workflows/**` or `tests/test_gates_workflow.py` in a commit; do not push/land the workflow patch; do not fabricate H202 or a new equity cross-section; do not re-probe exhausted sources; do not revert the two `-17.97%` spec lines or delete the new buy-hold test.