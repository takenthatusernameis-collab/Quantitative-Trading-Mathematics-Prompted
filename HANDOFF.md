Session: 2026-12-24 (Kilo). HEAD == origin/main == `910eb67`; the verified src/test fix is committed in `1f23615` (not uncommitted), and `910eb67` is handoff-docs-only on top. No prior agent assignment with an actionable item; NEXT_TASK.md remains maintainer-gated (research closed, workflow landing credential-blocked).

What changed (committed in `1f23615`; `910eb67` is docs-only on top):
- src/qtr/backtest/engine.py: added `_validated_vol_series` and routed the `crypto_cost_bps` Series path through it. The old path called `np.isfinite` on the raw Series, so object-dtype volatility Series (numeric object arrays, Decimal/Fraction/string/huge-int/None/bool elements, 0-d/non-0-d arrays) raised TypeError, and nullable Int64/Float64 with NA propagated `<NA>` instead of failing closed. The helper now: numeric dtypes (including nullable/Arrow numeric/bool) check NA + finiteness and pass through; non-numeric dtypes are element-wise validated with the same scalar type screen (accepts real int/float/np.number/0-d numeric arrays, rejects bool/string/Decimal/Fraction/complex/None/non-finite/huge-int/non-0-d arrays, converts accepted values to float64) and fail closed to a zero Series. Negative rows still clip to zero slippage; the scalar path is untouched.
- tests/test_cost_model.py: added `TestCryptoCostSeriesObjectAndNullable` (object numeric/int/0-d-array parity, non-numeric/non-finite fail-closed, non-0-d array, nullable NA, non-object inf, Arrow string/numeric) plus an `_object_series` helper.

What was verified (first-hand):
- `python -m pytest -q -W error tests/test_cost_model.py` → 209 passed.
- Engine-focused set (`test_cost_model.py`, `test_backtest_engine.py`, `test_engine_edge_stress.py`, `test_engine_metric_agreement.py`, `test_engine_total_return_consistency.py`) → 539 passed.
- Full suite excluding the maintainer-blocked workflow test: `PYTHONPATH=src python -m coverage run --branch -m pytest -q -W error --ignore=tests/test_gates_workflow.py` → 5710 passed, 48 skipped, 0 failed (654.99s); `coverage report --fail-under=100` → 100% (1968 stmts / 786 branches, 0 miss).
- Full lint/format: `python -m ruff check src tests run_*.py scripts` and `ruff format --check ...` → all pass (409 files).
- Repro matrix now: object Decimal/Fraction/string/huge-int/None/bool → 0.0; Int64/Float64 NA → 0.0; Arrow string → 0.0; Arrow numeric/categorical numeric match float; float negative rows clip [8,7,10]; float inf → 0.0; no exceptions.
- `python -m pytest -q -W error tests/test_gates_workflow.py` → still exactly the same 7 pre-existing failures (unpatched gates.yml), unrelated to this change.
- Sandbox note: `pip install -e . --no-deps` in this environment caused a numpy double-load under pytest-cov ("cannot load module more than once per process"); uninstalled qtr and used `PYTHONPATH=src` + `coverage run` instead. Repo code/tests unaffected.

What remains unresolved (blocked, not to be retried):
- The crypto-cost Series fix is committed in `1f23615` and verified (209 focused, 539 engine-focused, full 5710/48/0 at 100% coverage with the same content) — do NOT re-implement or re-commit it.
- .github/workflows/gates.yml contract fix is landing-ready but agent-unreachable: ghs_/App token lacks workflows scope; .github/workflows/** is restored from origin/main after every session and excluded from staging. Maintainer must land the patch with workflows-scoped credentials, then push outside checkpoint and confirm CI green.
- Research program CLOSED (H1–H201 exhausted/rejected; H199 size premium REJECT 3/8). H202 requires maintainer-authorized paid/consensus data source — do not fabricate H202 or re-probe exhausted/free sources.

Approaches already failed / must not be repeated:
- 39th+ identical push; committing/pushing through checkpoint; editing .github/workflows/**, tests/test_gates_workflow.py, .github/scripts/kilo-controller.sh.
- Re-implementing the engine fix (already committed in `1f23615`).
- Re-probing FRED/Binance/Chinese-futures/SEC XBRL/yfinance (durable free-data corrections already recorded).
- Declaring any new hypothesis/family or running another cross-section.
- Re-running pytest-cov in this sandbox (numpy double-load); use `coverage run` + PYTHONPATH=src.

One precise next task (next agent): the crypto Series fix is already committed in `1f23615` and verified (209 focused / 539 engine-focused / full 5710/48/0 at 100% coverage with the same content) — do NOT re-implement or re-commit it. The only remaining blocked item is the maintainer-gated workflow patch: with a workflows-scoped credential, apply `patches/0001-gates-workflow-contract-fix.patch`, verify contract, push outside checkpoint, confirm CI green. The post-engine-fix patched full-suite proof is now first-hand (Cycle 992): patched worktree → **5714 passed / 51 skipped / 0 failed, 100.00% branch coverage, 638.22s** (5717/48 minus 3 sandbox distribution skips); unpatched same content → 5707/7/51 with the 7 failures exactly the gated assertions. If neither landing nor paid-source authorization is possible → STOP/close. Do not select a substitute research task; research is closed.
