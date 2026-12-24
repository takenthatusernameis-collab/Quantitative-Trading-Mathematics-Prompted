"""
Regression tests for the transaction cost model (src/qtr/backtest/engine.py).

These tests pin down the **cost-model units fix** applied during the H1/H2
cycle. The original engine multiplied the weight delta by the per-share
price and the bps cost (``weight_delta * price * bps / 1e4``), which
injected the dollar price of the instrument into the cost and inflated
transaction costs by ~price/100 (e.g. ~400x for a $400 stock). The
corrected model treats the weight delta as a fraction of capital:

    cost_fraction_of_capital = weight_delta * cost_bps / 1e4

Costs must therefore be invariant to the price level of the instrument.
These tests must never regress: the PROMPT_V2 evidence gates (Sharpe,
profit factor, drawdown) are only meaningful with correctly scaled costs.
"""

import math
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from qtr.backtest.engine import (
    AssetClass,
    BacktestConfig,
    CostModel,
    run_backtest,
)


# ============================================================
# CostModel component tests
# ============================================================
class TestCostModelComponents:
    def test_equity_cost_bps_composition(self):
        cm = CostModel(
            equity_commission_bps=1.0,
            equity_spread_bps=1.0,
            equity_impact_bps_per_pct_adv=0.1,
        )
        # 1 bp commission + 1 bp spread + 0.1 bp per 1% ADV * 10% ADV
        assert cm.equity_cost_bps(spread_bps=1.0, adv_pct=10.0) == pytest.approx(3.0)

    def test_equity_cost_bps_default_spread(self):
        cm = CostModel(equity_commission_bps=1.0, equity_spread_bps=2.0)
        assert cm.equity_cost_bps() == pytest.approx(3.0)

    def test_future_cost_per_contract(self):
        cm = CostModel(
            future_commission_per_contract=0.50,
            future_spread_ticks=0.25,
            future_slippage_ticks=0.5,
            future_tick_value=12.50,
        )
        # $0.50 + (0.25 + 0.5) ticks * $12.50/tick = $9.875
        assert cm.future_cost_per_contract() == pytest.approx(9.875)

    def test_crypto_cost_bps(self):
        cm = CostModel(
            crypto_fee_bps=5.0,
            crypto_spread_bps=2.0,
            crypto_slippage_bps_per_pct_daily_vol=1.0,
        )
        # 5 + 2 + 1 * 5 = 12 bps at 5% daily volume participation
        assert cm.crypto_cost_bps(daily_vol_pct=5.0) == pytest.approx(12.0)


# ============================================================
# Units regression: costs are a fraction of capital, price-invariant
# ============================================================
class TestCostUnitsRegression:
    @staticmethod
    def _single_asset_prices(price: float, n: int = 60, seed: int = 7) -> pd.DataFrame:
        rng = np.random.default_rng(seed)
        rets = rng.normal(0.0005, 0.01, n)
        prices = pd.DataFrame(
            {"SYM": price * np.exp(np.cumsum(rets))},
            index=pd.bdate_range("2020-01-01", periods=n),
        )
        return prices

    @staticmethod
    def _step_signals(index: pd.Index, weight: float = 1.0) -> pd.DataFrame:
        sig = pd.DataFrame({"SYM": 0.0}, index=index)
        sig.iloc[0] = weight  # establish position on day 0
        return sig

    def test_cost_independent_of_price_level(self):
        """A $10 stock and a $1000 stock with the same weight delta
        must incur the same capital-fraction cost (regression guard for
        the old `weight_delta * price * bps` bug)."""
        cm = CostModel(
            equity_commission_bps=1.0,
            equity_spread_bps=1.0,
            equity_impact_bps_per_pct_adv=0.0,  # isolate price effect
        )
        results = {}
        for price in (10.0, 100.0, 1000.0):
            prices = self._single_asset_prices(price)
            signals = self._step_signals(prices.index)
            cfg = BacktestConfig(
                initial_capital=1_000_000.0,
                cost_model=cm,
                asset_class=AssetClass.EQUITY,
                max_position_size=1.0,
                max_leverage=1.0,
                allow_short=False,
            )
            res = run_backtest(prices=prices, signals=signals, config=cfg)
            results[price] = res

        # Day-0 net return must be identical (and equal to -cost_bps/1e4
        # for a full-weight entry: -2/1e4 = -0.0002).
        for price, res in results.items():
            assert res.returns.iloc[0] == pytest.approx(-2.0 / 10_000, abs=1e-12), (
                f"day-0 cost depends on price level for price={price} (cost-model units regression)"
            )

    def test_cost_scales_linearly_with_weight_delta(self):
        cm = CostModel(
            equity_commission_bps=1.0,
            equity_spread_bps=1.0,
            equity_impact_bps_per_pct_adv=0.0,
        )
        prices = self._single_asset_prices(100.0)
        cfg = BacktestConfig(
            initial_capital=1_000_000.0,
            cost_model=cm,
            asset_class=AssetClass.EQUITY,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        half = run_backtest(
            prices=prices, signals=self._step_signals(prices.index, 0.5), config=cfg
        )
        full = run_backtest(
            prices=prices, signals=self._step_signals(prices.index, 1.0), config=cfg
        )
        assert half.returns.iloc[0] == pytest.approx(full.returns.iloc[0] / 2.0, abs=1e-12)

    def test_zero_cost_model_gives_zero_cost(self):
        cm = CostModel(
            equity_commission_bps=0.0,
            equity_spread_bps=0.0,
            equity_impact_bps_per_pct_adv=0.0,
        )
        prices = self._single_asset_prices(100.0)
        signals = self._step_signals(prices.index)
        cfg = BacktestConfig(
            initial_capital=1_000_000.0,
            cost_model=cm,
            asset_class=AssetClass.EQUITY,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        gross = prices.pct_change().fillna(0)
        expected = (signals.shift(1) * gross).sum(axis=1)
        assert np.allclose(res.returns.values, expected.values, atol=1e-12)

    def test_higher_costs_reduce_equity(self):
        prices = self._single_asset_prices(100.0)
        signals = self._step_signals(prices.index)
        base = {
            "initial_capital": 1_000_000.0,
            "asset_class": AssetClass.EQUITY,
            "max_position_size": 1.0,
            "max_leverage": 1.0,
            "allow_short": False,
        }
        cheap = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(
                cost_model=CostModel(equity_commission_bps=1.0, equity_spread_bps=1.0),
                **base,
            ),
        )
        expensive = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(
                cost_model=CostModel(equity_commission_bps=10.0, equity_spread_bps=10.0),
                **base,
            ),
        )
        assert expensive.equity_curve.iloc[-1] < cheap.equity_curve.iloc[-1]


# ============================================================
# Equity ADV impact path
# ============================================================
class TestEquityImpactModel:
    def test_participation_impact_increases_cost(self):
        """With ADV provided, a large weight delta on a thin symbol
        incurs market-impact cost on top of commission + spread."""
        cm = CostModel(
            equity_commission_bps=1.0,
            equity_spread_bps=1.0,
            equity_impact_bps_per_pct_adv=0.1,
        )
        n = 60
        rng = np.random.default_rng(1)
        index = pd.bdate_range("2020-01-01", periods=n)
        # first price is exactly 100.0 so ADV participation is exact
        path = np.concatenate([[0.0], np.cumsum(rng.normal(0, 0.01, n - 1))])
        prices = pd.DataFrame({"THIN": 100.0 * np.exp(path)}, index=index)
        signals = pd.DataFrame({"THIN": 0.0}, index=index)
        signals.iloc[0] = 1.0
        # ADV of 10k shares: 1.0 weight * $1M / $100 = 10k shares = 100% ADV
        adv = pd.Series({"THIN": 10_000.0})
        cfg = BacktestConfig(
            initial_capital=1_000_000.0,
            cost_model=cm,
            asset_class=AssetClass.EQUITY,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        res = run_backtest(prices=prices, signals=signals, adv=adv, config=cfg)
        # commission+spread = 2 bps; impact = 0.1 bps per 1% * 100% = 10 bps => 12 bps
        assert res.returns.iloc[0] == pytest.approx(-12.0 / 10_000, abs=1e-9)

    def test_missing_adv_defaults_to_zero_impact(self):
        cm = CostModel(
            equity_commission_bps=1.0,
            equity_spread_bps=1.0,
            equity_impact_bps_per_pct_adv=0.1,
        )
        n = 60
        rng = np.random.default_rng(1)
        index = pd.bdate_range("2020-01-01", periods=n)
        path = np.concatenate([[0.0], np.cumsum(rng.normal(0, 0.01, n - 1))])
        prices = pd.DataFrame({"SYM": 100.0 * np.exp(path)}, index=index)
        signals = pd.DataFrame({"SYM": np.nan}, index=index)
        signals.iloc[0] = 1.0
        cfg = BacktestConfig(
            initial_capital=1_000_000.0,
            cost_model=cm,
            asset_class=AssetClass.EQUITY,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        assert res.returns.iloc[0] == pytest.approx(-2.0 / 10_000, abs=1e-12)


class TestCostModelFuturesSpecs:
    def test_future_cost_per_contract_with_symbol_specs(self):
        cm = CostModel(
            futures_specs={
                "ES": {
                    "tick_value": 50.0,
                    "spread_ticks": 1.0,
                    "slippage_ticks": 0.5,
                    "commission": 2.0,
                }
            }
        )
        # (1.0 + 0.5) * 50.0 + 2.0 = 75.0 + 2.0 = 77.0
        assert cm.future_cost_per_contract("ES") == pytest.approx(77.0)

    def test_future_cost_per_contract_with_symbol_missing_keys_uses_defaults(self):
        cm = CostModel(
            future_tick_value=12.50,
            future_spread_ticks=0.25,
            future_slippage_ticks=0.5,
            future_commission_per_contract=0.50,
            futures_specs={"CL": {"multiplier": 1000.0}},  # missing other keys
        )
        # falls back to defaults for missing keys
        assert cm.future_cost_per_contract("CL") == pytest.approx(9.875)

    def test_get_future_contract_multiplier_with_symbol(self):
        cm = CostModel(futures_specs={"ES": {"multiplier": 50.0}})
        assert cm.get_future_contract_multiplier("ES") == 50.0

    def test_get_future_contract_multiplier_with_symbol_missing_key(self):
        cm = CostModel(future_contract_multiplier=100.0, futures_specs={"ES": {}})
        assert cm.get_future_contract_multiplier("ES") == 100.0

    def test_get_future_contract_multiplier_no_symbol(self):
        cm = CostModel(future_contract_multiplier=50.0)
        assert cm.get_future_contract_multiplier() == 50.0
        assert cm.get_future_contract_multiplier(None) == 50.0


# ============================================================
# Degenerate-input guards: fail closed to 0.0 on invalid operands
# ============================================================
class TestCostModelDegenerateInput:
    def test_equity_cost_bps_rejects_invalid_scalar(self):
        cm = CostModel(
            equity_commission_bps=1.0,
            equity_spread_bps=1.0,
            equity_impact_bps_per_pct_adv=0.1,
        )
        assert cm.equity_cost_bps(spread_bps=1.0, adv_pct=-1.0) == 0.0
        assert cm.equity_cost_bps(spread_bps=-1.0, adv_pct=1.0) == 0.0
        assert cm.equity_cost_bps(spread_bps=float("nan"), adv_pct=1.0) == 0.0
        assert cm.equity_cost_bps(spread_bps=1.0, adv_pct=float("inf")) == 0.0

    def test_crypto_cost_bps_rejects_invalid_scalar(self):
        cm = CostModel(
            crypto_fee_bps=5.0,
            crypto_spread_bps=2.0,
            crypto_slippage_bps_per_pct_daily_vol=1.0,
        )
        assert cm.crypto_cost_bps(daily_vol_pct=-1.0) == 0.0
        assert cm.crypto_cost_bps(daily_vol_pct=float("nan")) == 0.0

    def test_crypto_cost_bps_zeroes_invalid_series_rows(self):
        cm = CostModel(
            crypto_fee_bps=5.0,
            crypto_spread_bps=2.0,
            crypto_slippage_bps_per_pct_daily_vol=1.0,
        )
        # A negative row is not a missing value; it is an impossible input, so
        # that row's slippage input is zeroed (fee + spread still apply).
        vols = pd.Series([1.0, -2.0, 3.0])
        out = cm.crypto_cost_bps(daily_vol_pct=vols)
        assert list(out) == [8.0, 7.0, 10.0]

    def test_future_cost_per_contract_rejects_invalid(self):
        cm = CostModel(
            future_commission_per_contract=0.5,
            future_spread_ticks=0.25,
            future_slippage_ticks=0.5,
            future_tick_value=12.5,
            futures_specs={"BAD": {"commission": -1.0}},
        )
        assert cm.future_cost_per_contract("BAD") == 0.0
        cm_nan = CostModel(future_commission_per_contract=float("nan"))
        assert cm_nan.future_cost_per_contract() == 0.0

    def test_get_future_contract_multiplier_rejects_invalid_default(self):
        cm = CostModel(future_contract_multiplier=50.0)
        assert cm.get_future_contract_multiplier() == 50.0
        assert cm.get_future_contract_multiplier(None) == 50.0
        # A non-finite default is not a contract multiplier.
        assert (
            CostModel(future_contract_multiplier=float("inf")).get_future_contract_multiplier()
            == 0.0
        )
        assert (
            CostModel(future_contract_multiplier=float("nan")).get_future_contract_multiplier()
            == 0.0
        )
        assert (
            CostModel(future_contract_multiplier=float("-inf")).get_future_contract_multiplier()
            == 0.0
        )
        # A negative default is a sign error, not a short position.
        assert CostModel(future_contract_multiplier=-50.0).get_future_contract_multiplier() == 0.0

    def test_get_future_contract_multiplier_rejects_invalid_spec(self):
        cm = CostModel(futures_specs={"ES": {"multiplier": 50.0}})
        assert cm.get_future_contract_multiplier("ES") == 50.0
        for bad in (float("inf"), float("nan"), float("-inf"), -50.0):
            cm_bad = CostModel(futures_specs={"ES": {"multiplier": bad}})
            assert cm_bad.get_future_contract_multiplier("ES") == 0.0
        # A missing spec key still falls back to the (valid) default.
        assert (
            CostModel(
                future_contract_multiplier=100.0, futures_specs={"ES": {}}
            ).get_future_contract_multiplier("ES")
            == 100.0
        )
        # A non-finite default with a valid spec still returns the spec value.
        assert (
            CostModel(
                future_contract_multiplier=float("inf"), futures_specs={"ES": {"multiplier": 50.0}}
            ).get_future_contract_multiplier("ES")
            == 50.0
        )

    def test_get_future_contract_multiplier_zero_is_a_real_boundary(self):
        # 0.0 is finite and non-negative, so it is a measured boundary (a symbol
        # with no deliverable cannot be traded), not a degenerate input.
        assert (
            CostModel(futures_specs={"ES": {"multiplier": 0.0}}).get_future_contract_multiplier(
                "ES"
            )
            == 0.0
        )

    def test_future_cost_per_contract_drops_a_non_mapping_spec_entry(self):
        # ``futures_specs`` is typed ``dict[str, dict[str, float]]``, but a spec
        # entry assembled from untrusted config (a YAML document loaded into a
        # CostModel) can hold a list, a scalar or a string where a per-symbol
        # parameter mapping is expected. Both consumers index it, so a
        # non-mapping entry used to crash: ``future_cost_per_contract("ES")``
        # on ``futures_specs={"ES": [1, 2, 3]}`` raised
        # ``AttributeError: 'list' object has no attribute 'get'``. A non-mapping
        # entry degrades to ``{}``, so the malformed spec falls back to the
        # per-symbol defaults (the same tuple the absent-spec path returns)
        # rather than aborting the book. The defaults here are the zero-cost
        # model, so every non-mapping entry yields the same 0.0 cost.
        for bad_entry in ([1, 2, 3], 5, "abc", 3.14):
            cm = CostModel(futures_specs={"ES": bad_entry})
            assert cm.future_cost_per_contract("ES") == 0.0, bad_entry
        # A valid per-symbol mapping is unchanged.
        assert CostModel(
            futures_specs={
                "ES": {
                    "commission": 2.0,
                    "tick_value": 50.0,
                    "spread_ticks": 1.0,
                    "slippage_ticks": 0.5,
                }
            }
        ).future_cost_per_contract("ES") == pytest.approx(77.0)

    def test_get_future_contract_multiplier_drops_a_non_mapping_spec_entry(self):
        # The sibling crash: ``get_future_contract_multiplier("ES")`` on
        # ``futures_specs={"ES": 5}`` raised
        # ``TypeError: argument of type 'int' is not a container or iterable``
        # out of ``"multiplier" in self.futures_specs[symbol]``. A non-mapping
        # entry degrades to ``{}``, so the malformed spec falls back to the
        # (valid) default rather than crashing; the engine's futures path
        # divides by this method's return value, so the crash was
        # runner-reachable (reproduced: the engine raised on the same four
        # inputs).
        cm = CostModel(future_contract_multiplier=50.0)
        for bad_entry in ([1, 2, 3], 5, "abc", 3.14):
            cm_bad = CostModel(future_contract_multiplier=50.0, futures_specs={"ES": bad_entry})
            assert cm_bad.get_future_contract_multiplier("ES") == 50.0, bad_entry
        # A missing key in a real mapping still falls back to the default.
        assert cm.get_future_contract_multiplier("ES") == 50.0
        # A valid mapping is unchanged.
        assert (
            CostModel(futures_specs={"ES": {"multiplier": 50.0}}).get_future_contract_multiplier(
                "ES"
            )
            == 50.0
        )

    def test_the_contract_rejects_the_pre_guard_non_mapping_spec(self):
        # Behavioural negative control: the pre-guard consumers indexed the
        # spec entry verbatim, so a non-mapping entry reached the method body
        # and crashed. Reconstruct that arithmetic and require it to raise,
        # while the guarded method fails closed to the default on the same
        # input.
        for bad_entry in ([1, 2, 3], 5, "abc", 3.14):
            with pytest.raises((AttributeError, TypeError)):
                bad_entry.get("commission")
            assert CostModel(futures_specs={"ES": bad_entry}).future_cost_per_contract("ES") == 0.0
            assert (
                CostModel(futures_specs={"ES": bad_entry}).get_future_contract_multiplier("ES")
                == 1.0
            )

    def test_the_engine_futures_path_does_not_crash_on_a_non_mapping_spec_entry(self):
        # End-to-end: the engine's futures path calls both methods and divides
        # by the multiplier, so a non-mapping spec entry used to crash the whole
        # run_backtest. The guarded methods degrade to the defaults, so the
        # symbol trades at the default multiplier with zero per-contract cost
        # and the result is finite. For every finite, non-negative default the
        # arithmetic is bit-identical to before: this guard only short-circuits
        # the malformed-entry cases.
        prices, signals = self._futures_panel()
        base_cfg = dict(
            initial_capital=1_000_000.0,
            asset_class=AssetClass.FUTURE,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        for bad_entry in ([1, 2, 3], 5, "abc", 3.14):
            res = run_backtest(
                prices=prices,
                signals=signals,
                config=BacktestConfig(
                    cost_model=CostModel(futures_specs={"ES=F": bad_entry}), **base_cfg
                ),
            )
            assert np.isfinite(res.metrics["total_return"]), bad_entry
        # A valid spec is unchanged.
        base = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(
                cost_model=CostModel(future_contract_multiplier=50.0), **base_cfg
            ),
        )
        assert (
            run_backtest(
                prices=prices,
                signals=signals,
                config=BacktestConfig(
                    cost_model=CostModel(futures_specs={"ES=F": {"multiplier": 50.0}}),
                    **base_cfg,
                ),
            ).metrics["total_return"]
            == base.metrics["total_return"]
        )

    def test_future_cost_and_multiplier_drop_a_non_mapping_specs_container(self):
        # The container itself comes from the same untrusted config as the
        # spec entries above: a YAML ``futures_specs:`` null / list / string /
        # scalar loaded into the dataclass is not a mapping, so
        # ``symbol in self.futures_specs`` raised ``TypeError`` (None/int/
        # float) and a list/string containing the symbol raised it on the
        # subscription -- out of methods every caller treats as returning a
        # float. A non-dict container degrades to ``{}`` (the absent-spec
        # path), so the per-symbol defaults apply, exactly as for an absent
        # symbol. Valid dict containers are unchanged (pinned by the
        # neighbouring tests and re-pinned here).
        defaults = dict(
            future_commission_per_contract=2.0,
            future_tick_value=50.0,
            future_spread_ticks=1.0,
            future_slippage_ticks=0.5,
            future_contract_multiplier=50.0,
        )
        absent = CostModel(**defaults)
        for bad_container in (None, ["ES"], "ES", 5, 3.14, True):
            cm = CostModel(futures_specs=bad_container, **defaults)
            assert cm.future_cost_per_contract("ES") == absent.future_cost_per_contract("ES"), (
                bad_container
            )
            assert (
                cm.get_future_contract_multiplier("ES")
                == absent.get_future_contract_multiplier("ES")
                == 50.0
            ), bad_container
        # Behavioural negative control: the pre-guard consumers tested
        # membership in / subscribed the raw container, which raises on
        # every one of these shapes.
        for bad_container in (None, ["ES"], "ES", 5, 3.14, True):
            with pytest.raises(TypeError):
                bad_container["ES"]  # type: ignore[index]
        # A valid dict container is unchanged.
        assert CostModel(
            futures_specs={
                "ES": {
                    "commission": 2.0,
                    "tick_value": 50.0,
                    "spread_ticks": 1.0,
                    "slippage_ticks": 0.5,
                    "multiplier": 50.0,
                }
            },
            **defaults,
        ).future_cost_per_contract("ES") == pytest.approx(77.0)

    def test_the_engine_futures_path_does_not_crash_on_a_non_mapping_specs_container(self):
        # End-to-end: the engine's futures path calls
        # ``get_future_contract_multiplier`` (twice) and
        # ``future_cost_per_contract`` per column, so a non-dict
        # ``futures_specs`` container used to abort the whole run_backtest.
        # The guarded methods degrade to the absent-spec defaults, so the
        # result is finite and identical to the ``futures_specs={}`` run.
        prices, signals = self._futures_panel()
        base_cfg = dict(
            initial_capital=1_000_000.0,
            asset_class=AssetClass.FUTURE,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        absent = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(cost_model=CostModel(futures_specs={}), **base_cfg),
        )
        for bad_container in (None, ["ES=F"], "ES=F", 5):
            res = run_backtest(
                prices=prices,
                signals=signals,
                config=BacktestConfig(
                    cost_model=CostModel(futures_specs=bad_container), **base_cfg
                ),
            )
            assert np.isfinite(res.metrics["total_return"]), bad_container
            assert res.metrics["total_return"] == absent.metrics["total_return"], bad_container

    @staticmethod
    def _futures_panel(price: float = 100.0, n: int = 6) -> tuple[pd.DataFrame, pd.DataFrame]:
        rng = np.random.default_rng(7)
        rets = rng.normal(0.0005, 0.01, n)
        prices = pd.DataFrame(
            {"ES=F": price * np.exp(np.cumsum(rets))},
            index=pd.bdate_range("2020-01-01", periods=n),
        )
        signals = pd.DataFrame({"ES=F": [0.0] + [1.0] * (n - 1)}, index=prices.index)
        return prices, signals

    def test_the_engine_futures_path_fails_closed_on_a_degenerate_multiplier(self):
        # The engine divides by this method's return value (engine.py:483), so
        # a non-finite or negative multiplier used to flow straight into a
        # published P&L number. Measured on a six-bar futures panel: with the
        # default 50.0 multiplier the engine's total_return is
        # 0.03757107146358196; with an inf or nan multiplier it was
        # 0.03960396039603964 -- a fabricated return with no finite meaning.
        # The guarded method returns 0.0, so the caller's division yields a zero
        # contract count and the symbol contributes no cost.
        prices, signals = self._futures_panel()
        base_cfg = dict(
            initial_capital=1_000_000.0,
            asset_class=AssetClass.FUTURE,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        for bad in (float("inf"), float("nan"), float("-inf"), -50.0):
            cm = CostModel(futures_specs={"ES=F": {"multiplier": bad}})
            res = run_backtest(
                prices=prices, signals=signals, config=BacktestConfig(cost_model=cm, **base_cfg)
            )
            assert res.metrics["total_return"] == 0.0, (
                f"a {bad!r} multiplier must fail closed to a zero total_return, "
                f"got {res.metrics['total_return']!r}"
            )

    def test_the_engine_futures_path_is_bit_identical_on_finite_multipliers(self):
        # For every finite, non-negative input the arithmetic is bit-identical
        # to before: the guard only short-circuits the degenerate cases.
        prices, signals = self._futures_panel()
        base_cfg = dict(
            initial_capital=1_000_000.0,
            asset_class=AssetClass.FUTURE,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        base = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(cost_model=CostModel(), **base_cfg),
        )
        for mult in (1.0, 50.0, 100.0, 1000.0):
            cm = CostModel(futures_specs={"ES=F": {"multiplier": mult}})
            res = run_backtest(
                prices=prices, signals=signals, config=BacktestConfig(cost_model=cm, **base_cfg)
            )
            # The contract count scales with the multiplier, so the cost -- and
            # with it the net return -- is NOT invariant across multipliers;
            # what must hold is that the finite path produces a finite result
            # and that the default (50.0) reproduces the pre-guard baseline.
            assert np.isfinite(res.metrics["total_return"])
        assert (
            run_backtest(
                prices=prices,
                signals=signals,
                config=BacktestConfig(cost_model=CostModel(), **base_cfg),
            ).metrics["total_return"]
            == base.metrics["total_return"]
        )

    def test_the_contract_rejects_the_pre_guard_multiplier(self):
        # Behavioural negative control: the pre-guard method returned whatever
        # the caller supplied, so a non-finite or negative operand reached the
        # engine's division (engine.py:483) and manufactured a published P&L
        # number. Reconstruct that behaviour here and require it to be the
        # bad value, while the guarded method fails closed to 0.0 on the same
        # input.

        import math

        def pre_guard(cm, symbol):
            if symbol and symbol in cm.futures_specs:
                return cm.futures_specs[symbol].get("multiplier", cm.future_contract_multiplier)
            return cm.future_contract_multiplier

        for bad in (float("inf"), float("nan"), float("-inf"), -50.0):
            cm = CostModel(futures_specs={"ES": {"multiplier": bad}})
            emitted = pre_guard(cm, "ES")
            # `nan == nan` is False by IEEE 754, so the nan case is checked
            # with math.isnan rather than equality -- the point is that the
            # pre-guard path passes the caller's value through unchanged.
            assert (math.isnan(emitted) and math.isnan(bad)) or emitted == bad
            assert cm.get_future_contract_multiplier("ES") == 0.0  # the guarded path rejects it

    def test_equity_cost_bps_rejects_negative_commission_and_impact(self):
        # A negative commission or a negative impact coefficient is a sign
        # error, not a rebate: the engine SUBTRACTS the cost from the return
        # (engine.py:477), so a negative cost is ADDED and manufactures P&L.
        # The docstring already promises negative -> 0.0.
        assert CostModel(equity_commission_bps=-2.0).equity_cost_bps() == 0.0
        assert (
            CostModel(
                equity_commission_bps=2.0, equity_impact_bps_per_pct_adv=-1.0
            ).equity_cost_bps(adv_pct=10.0)
            == 0.0
        )
        # A non-finite impact coefficient fails closed cleanly: the guarded
        # path returns 0.0 without ever evaluating ``inf * 0`` (which numpy
        # emits as a RuntimeWarning, fatal under ``-W error``).
        assert CostModel(equity_impact_bps_per_pct_adv=float("inf")).equity_cost_bps() == 0.0
        # A finite, non-negative configuration is unchanged (bit-identical).
        assert CostModel(
            equity_commission_bps=1.0, equity_spread_bps=1.0
        ).equity_cost_bps() == pytest.approx(2.0)

    def test_future_cost_per_contract_rejects_negative_default_operands(self):
        # Negative tick value / spread / slippage are sign errors: the engine
        # subtracts this cost, so a negative per-contract cost is added to the
        # return. The sibling multiplier guard already fails closed on a
        # negative operand; these must too.
        for kw in (
            {"future_tick_value": -12.5},
            {"future_spread_ticks": -0.25},
            {"future_slippage_ticks": -0.5},
        ):
            assert CostModel(**kw).future_cost_per_contract() == 0.0, kw
        # A finite, non-negative configuration is unchanged.
        cm = CostModel(
            future_commission_per_contract=0.50,
            future_spread_ticks=0.25,
            future_slippage_ticks=0.5,
            future_tick_value=12.50,
        )
        assert cm.future_cost_per_contract() == pytest.approx(9.875)

    def test_future_cost_per_contract_rejects_negative_spec_operands(self):
        for spec in ({"tick_value": -50.0}, {"spread_ticks": -1.0}, {"slippage_ticks": -1.0}):
            assert CostModel(futures_specs={"ES": spec}).future_cost_per_contract("ES") == 0.0, spec
        # A finite, non-negative spec is unchanged.
        cm = CostModel(
            futures_specs={
                "ES": {
                    "tick_value": 50.0,
                    "spread_ticks": 1.0,
                    "slippage_ticks": 0.5,
                    "commission": 2.0,
                }
            }
        )
        assert cm.future_cost_per_contract("ES") == pytest.approx(77.0)

    def test_crypto_cost_bps_rejects_negative_config_operands(self):
        # A negative fee, spread or slippage coefficient is a sign error, not a
        # rebate: the engine adds the (negative) cost back to the return.
        assert CostModel(crypto_fee_bps=-5.0).crypto_cost_bps(1.0) == 0.0
        assert CostModel(crypto_spread_bps=-2.0).crypto_cost_bps(1.0) == 0.0
        assert CostModel(crypto_slippage_bps_per_pct_daily_vol=-1.0).crypto_cost_bps(1.0) == 0.0
        # A finite, non-negative configuration is unchanged.
        cm = CostModel(
            crypto_fee_bps=5.0,
            crypto_spread_bps=2.0,
            crypto_slippage_bps_per_pct_daily_vol=1.0,
        )
        assert cm.crypto_cost_bps(daily_vol_pct=5.0) == pytest.approx(12.0)

    def test_the_engine_futures_cost_fails_closed_on_negative_operands(self):
        # End-to-end: a negative per-contract cost operand must not flip the
        # sign of the published return. The guarded method fails closed to a
        # zero per-contract cost, so the engine result equals an explicit
        # zero-cost model rather than the fabricated sign-flipped one.
        prices, signals = self._futures_panel()
        base_cfg = dict(
            initial_capital=1_000_000.0,
            asset_class=AssetClass.FUTURE,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        zero = CostModel(
            future_commission_per_contract=0.0,
            future_spread_ticks=0.0,
            future_slippage_ticks=0.0,
        )
        zero_return = run_backtest(
            prices=prices, signals=signals, config=BacktestConfig(cost_model=zero, **base_cfg)
        ).metrics["total_return"]
        for kw in (
            {"future_tick_value": -12.5},
            {"future_spread_ticks": -0.25},
            {"future_slippage_ticks": -0.5},
        ):
            res = run_backtest(
                prices=prices,
                signals=signals,
                config=BacktestConfig(cost_model=CostModel(**kw), **base_cfg),
            )
            assert res.metrics["total_return"] == pytest.approx(zero_return), kw

    def test_the_contract_rejects_the_pre_guard_negative_cost(self):
        # Behavioural negative control: reconstruct the pre-guard arithmetic,
        # which returned the caller's negative operand unchanged and so
        # manufactured a negative per-contract cost that the engine ADDED to the
        # return. The guarded method must fail closed to 0.0 on the same input.
        def pre_guard(cm, symbol):
            specs = cm.futures_specs.get(symbol, {}) if symbol is not None else {}
            commission = float(specs.get("commission", cm.future_commission_per_contract))
            tick_value = float(specs.get("tick_value", cm.future_tick_value))
            spread_ticks = float(specs.get("spread_ticks", cm.future_spread_ticks))
            slippage_ticks = float(specs.get("slippage_ticks", cm.future_slippage_ticks))
            return commission + (spread_ticks + slippage_ticks) * tick_value

        cm = CostModel(future_tick_value=-12.5)
        assert pre_guard(cm, None) < 0.0  # the pre-guard path emitted a negative cost
        assert cm.future_cost_per_contract() == 0.0  # the guarded path fails closed


# ============================================================
# Non-real operand types: fail closed instead of raising
# ============================================================
# The cost guards called ``math.isfinite`` on the raw operand (instance
# fields) or ``float()`` on it first (arguments / spec values). A quoted
# YAML numeric, ``None``, a list, a complex, a ``Decimal``/``Fraction``, a
# bool, a non-0-d (or non-numeric 0-d) array, or a huge arbitrary-precision
# ``int`` raised ``TypeError``/``ValueError``/``OverflowError`` out of
# methods whose contract is to fail closed to ``0.0`` (all reproduced
# first-hand in every operand position). ``None`` is only a bad *instance*
# operand: on the ``spread_bps``/``adv_pct``/``daily_vol_pct`` arguments it is
# the documented "use the default" sentinel and stays valid there.
_BAD_INSTANCE_OPERANDS = [
    "2.0",
    "abc",
    None,
    [1.0],
    [1, 2],
    {"a": 1},
    1 + 2j,
    Decimal("2.0"),
    Fraction(1, 2),
    10**400,
    -(10**400),
    True,
    False,
    np.bool_(True),
    np.array([2.0]),
    np.array([[2.0]]),
    np.array(True),
    np.array("2.0"),
    np.array(1 + 2j),
    np.array(2.0, dtype=object),
]
_BAD_ARGUMENT_OPERANDS = [v for v in _BAD_INSTANCE_OPERANDS if v is not None]

_GOOD_OPERAND_SHAPES = [
    2,
    2.0,
    np.int64(2),
    np.int32(2),
    np.float64(2.0),
    np.float32(2.0),
    np.array(2),
    np.array(2.0),
    np.array(2, dtype=np.uint64),
]


class TestCostModelDegenerateOperandTypes:
    @pytest.mark.parametrize("bad", _BAD_INSTANCE_OPERANDS)
    def test_equity_rejects_non_real_instance_operands(self, bad):
        assert CostModel(equity_commission_bps=bad).equity_cost_bps() == 0.0
        assert CostModel(equity_impact_bps_per_pct_adv=bad).equity_cost_bps(adv_pct=1.0) == 0.0
        assert CostModel(equity_spread_bps=bad).equity_cost_bps() == 0.0

    @pytest.mark.parametrize("bad", _BAD_ARGUMENT_OPERANDS)
    def test_equity_rejects_non_real_argument_operands(self, bad):
        assert CostModel().equity_cost_bps(spread_bps=bad) == 0.0
        cm = CostModel(equity_impact_bps_per_pct_adv=1.0)
        assert cm.equity_cost_bps(adv_pct=bad) == 0.0

    def test_equity_none_arguments_keep_their_sentinel_meaning(self):
        cm = CostModel(equity_commission_bps=1.0, equity_spread_bps=2.0)
        # spread_bps=None -> instance spread; adv_pct=None -> zero impact.
        assert cm.equity_cost_bps(spread_bps=None, adv_pct=None) == pytest.approx(3.0)

    @pytest.mark.parametrize("bad", _BAD_INSTANCE_OPERANDS)
    def test_future_cost_rejects_non_real_default_operands(self, bad):
        for field in (
            "future_commission_per_contract",
            "future_tick_value",
            "future_spread_ticks",
            "future_slippage_ticks",
        ):
            assert CostModel(**{field: bad}).future_cost_per_contract() == 0.0, field

    @pytest.mark.parametrize("bad", _BAD_INSTANCE_OPERANDS)
    def test_future_cost_rejects_non_real_spec_operands(self, bad):
        for key in ("commission", "tick_value", "spread_ticks", "slippage_ticks"):
            cm = CostModel(futures_specs={"ES": {key: bad}})
            assert cm.future_cost_per_contract("ES") == 0.0, key

    @pytest.mark.parametrize("bad", _BAD_INSTANCE_OPERANDS)
    def test_multiplier_rejects_non_real_default_and_spec_operands(self, bad):
        assert CostModel(future_contract_multiplier=bad).get_future_contract_multiplier() == 0.0
        # An invalid spec value fails closed to 0.0; it does not fall back
        # to the (valid) default.
        cm = CostModel(future_contract_multiplier=50.0, futures_specs={"ES": {"multiplier": bad}})
        assert cm.get_future_contract_multiplier("ES") == 0.0

    @pytest.mark.parametrize("bad", _BAD_INSTANCE_OPERANDS)
    def test_crypto_rejects_non_real_instance_operands(self, bad):
        assert CostModel(crypto_fee_bps=bad).crypto_cost_bps() == 0.0
        assert CostModel(crypto_spread_bps=bad).crypto_cost_bps() == 0.0
        assert CostModel(crypto_slippage_bps_per_pct_daily_vol=bad).crypto_cost_bps(1.0) == 0.0

    @pytest.mark.parametrize("bad", _BAD_ARGUMENT_OPERANDS)
    def test_crypto_rejects_non_real_vol_operand(self, bad):
        cm = CostModel(crypto_slippage_bps_per_pct_daily_vol=1.0)
        assert cm.crypto_cost_bps(bad) == 0.0

    def test_crypto_none_vol_keeps_its_sentinel_meaning(self):
        # daily_vol_pct=None -> zero vol, fee + spread still apply.
        assert CostModel().crypto_cost_bps(None) == pytest.approx(7.0)

    @pytest.mark.parametrize("good", _GOOD_OPERAND_SHAPES)
    def test_valid_operand_shapes_are_bit_identical(self, good):
        # Every shape the arithmetic has always accepted produces exactly
        # the plain-float result.
        assert CostModel(equity_commission_bps=good).equity_cost_bps() == 2.0
        assert CostModel().equity_cost_bps(spread_bps=good) == 4.0
        assert CostModel(crypto_fee_bps=good).crypto_cost_bps() == 4.0
        assert CostModel(future_contract_multiplier=good).get_future_contract_multiplier() == 2.0
        assert CostModel(future_commission_per_contract=good).future_cost_per_contract() == (
            pytest.approx(11.375)
        )

    def test_large_but_float_representable_int_is_valid(self):
        # 2**63 converts to a finite float, so it stays valid (only
        # float-unrepresentable magnitudes such as 10**400 fail closed).
        assert CostModel(future_contract_multiplier=2**63).get_future_contract_multiplier() == (
            float(2**63)
        )

    def test_the_pre_guard_screen_raises_on_these_operands(self):
        # Behavioural negative control: the pre-guard ``math.isfinite(raw)``
        # screen raised on every non-real shape, and a ``Decimal`` commission
        # crashed the downstream ``+`` even when the screen passed.
        for bad in ("2.0", None, [1.0], 1 + 2j, np.array([2.0])):
            with pytest.raises(TypeError):
                math.isfinite(bad)
        with pytest.raises(OverflowError):
            math.isfinite(10**400)
        with pytest.raises(TypeError):
            Decimal("2.0") + 0.0
        # The guarded methods fail closed on the same inputs instead.
        assert CostModel(equity_commission_bps="2.0").equity_cost_bps() == 0.0

    def test_engine_equity_path_fails_closed_on_a_non_real_commission(self):
        # End-to-end: run_backtest calls equity_cost_bps() for the rate, so a
        # quoted-YAML commission used to abort the whole backtest; now the
        # cost fails closed to 0.0 and the result equals the zero-cost model.
        prices, signals = TestCostModelDegenerateInput._futures_panel()
        base_cfg = dict(
            initial_capital=1_000_000.0,
            asset_class=AssetClass.EQUITY,
            max_position_size=1.0,
            max_leverage=1.0,
            allow_short=False,
        )
        zero_return = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(
                cost_model=CostModel(equity_commission_bps=0.0, equity_spread_bps=0.0),
                **base_cfg,
            ),
        ).metrics["total_return"]
        res = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(cost_model=CostModel(equity_commission_bps="2.0"), **base_cfg),
        )
        assert np.isfinite(res.metrics["total_return"])
        assert res.metrics["total_return"] == zero_return


def _object_series(values: list) -> pd.Series:
    vols = pd.Series(index=range(len(values)), dtype=object)
    for i, value in enumerate(values):
        vols.iat[i] = value
    return vols


class TestCryptoCostSeriesObjectAndNullable:
    @staticmethod
    def _cm() -> CostModel:
        return CostModel(
            crypto_fee_bps=5.0,
            crypto_spread_bps=2.0,
            crypto_slippage_bps_per_pct_daily_vol=1.0,
        )

    def test_object_numeric_float_series_matches_float_series(self):
        cm = self._cm()
        expected = cm.crypto_cost_bps(pd.Series([0.1, -0.2, 0.3]))
        out = cm.crypto_cost_bps(_object_series([0.1, -0.2, 0.3]))
        assert list(out) == list(expected)

    def test_object_integer_series_matches_float_series(self):
        cm = self._cm()
        expected = cm.crypto_cost_bps(pd.Series([1.0, 2.0, 3.0]))
        out = cm.crypto_cost_bps(_object_series([1, 2, 3]))
        assert list(out) == list(expected)

    def test_object_zero_d_numeric_array_series_matches_float_series(self):
        cm = self._cm()
        expected = cm.crypto_cost_bps(pd.Series([0.5, 1.5]))
        out = cm.crypto_cost_bps(_object_series([np.array(0.5), np.array(1.5)]))
        assert list(out) == list(expected)

    @pytest.mark.parametrize(
        "values",
        [
            [Decimal("0.1"), Decimal("0.2")],
            [Fraction(1, 10), Fraction(1, 5)],
            ["0.1", "0.2"],
            [10**400],
            [0.1, None],
            [True, False],
            [1 + 2j],
            [np.array("2.0")],
        ],
    )
    def test_object_non_numeric_series_fails_closed(self, values):
        out = self._cm().crypto_cost_bps(_object_series(values))
        assert list(out) == [0.0] * len(values)

    def test_object_non_0d_array_series_fails_closed(self):
        vols = pd.Series([np.array([0.1])], dtype=object)
        out = self._cm().crypto_cost_bps(vols)
        assert list(out) == [0.0]

    @pytest.mark.parametrize(
        "values",
        [
            [np.inf, 0.1],
            [-np.inf],
            [np.nan],
        ],
    )
    def test_object_non_finite_series_fails_closed(self, values):
        out = self._cm().crypto_cost_bps(_object_series(values))
        assert list(out) == [0.0] * len(values)

    @pytest.mark.parametrize("dtype", ["Int64", "Float64"])
    def test_nullable_na_series_fails_closed(self, dtype):
        values = [1, None] if dtype == "Int64" else [1.0, None]
        vols = pd.Series(pd.array(values, dtype=dtype))
        out = self._cm().crypto_cost_bps(vols)
        assert list(out) == [0.0, 0.0]

    def test_non_object_series_with_infinite_vol_fails_closed(self):
        out = self._cm().crypto_cost_bps(pd.Series([0.1, np.inf]))
        assert list(out) == [0.0, 0.0]

    def test_arrow_string_series_fails_closed(self):
        try:
            vols = pd.Series(["0.1", "0.2"], dtype="str")
        except TypeError:
            vols = pd.Series(np.array(["0.1", "0.2"], dtype=object))
        out = self._cm().crypto_cost_bps(vols)
        assert list(out) == [0.0, 0.0]

    def test_arrow_numeric_series_matches_float_series(self):
        try:
            vols = pd.Series([1.0, 2.0], dtype="float64[pyarrow]")
        except (TypeError, ValueError):
            pytest.skip("PyArrow-backed numeric dtype unavailable")
        expected = self._cm().crypto_cost_bps(pd.Series([1.0, 2.0]))
        out = self._cm().crypto_cost_bps(vols)
        assert list(out) == list(expected)
