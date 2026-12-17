"""
Regression tests for the vectorized backtesting engine
(src/qtr/backtest/engine.py).

Pins down the engine invariants that the H1/H2/H3 experiments depend on:
leverage normalization, position-size caps, short-sale clipping,
trade extraction, metric computation, and the absence of look-ahead
(signals at time t earn returns from t+1 onward).
"""

import sys
import warnings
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
    BacktestResult,
    CostModel,
    VectorizedBacktester,
    _adv_for_symbol,
    run_backtest,
)


def _make_prices(n: int = 100, seed: int = 42, symbols=("A", "B")) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2020-01-01", periods=n)
    data = {}
    for sym in symbols:
        rets = rng.normal(0.0004, 0.01, n)
        data[sym] = 100.0 * np.exp(np.cumsum(rets))
    return pd.DataFrame(data, index=index)


def _make_config(**overrides) -> BacktestConfig:
    defaults = {
        "initial_capital": 1_000_000.0,
        "cost_model": CostModel(
            equity_commission_bps=0.0,
            equity_spread_bps=0.0,
            equity_impact_bps_per_pct_adv=0.0,
        ),
        "asset_class": AssetClass.EQUITY,
        "max_position_size": 1.0,
        "max_leverage": 1.0,
        "allow_short": False,
    }
    defaults.update(overrides)
    return BacktestConfig(**defaults)


# ============================================================
# Constraint enforcement
# ============================================================
class TestConstraints:
    def test_leverage_normalization(self):
        """Gross leverage must be normalized down to max_leverage."""
        prices = _make_prices(symbols=("A", "B"))
        signals = pd.DataFrame(2.0, index=prices.index, columns=prices.columns)  # gross = 4
        cfg = _make_config(max_leverage=1.0)
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        gross = res.positions.abs().sum(axis=1)
        assert (gross <= 1.0 + 1e-12).all()

    def test_leverage_not_normalized_when_within_limit(self):
        prices = _make_prices(symbols=("A", "B"))
        signals = pd.DataFrame(0.25, index=prices.index, columns=prices.columns)  # gross = 0.5
        cfg = _make_config(max_leverage=1.0)
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        gross = res.positions.abs().sum(axis=1)
        assert np.allclose(gross.values, 0.5)

    def test_max_position_size_cap(self):
        prices = _make_prices(symbols=("A",))
        signals = pd.DataFrame(5.0, index=prices.index, columns=prices.columns)
        cfg = _make_config(max_position_size=0.5, max_leverage=2.0)
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        assert (res.positions.abs() <= 0.5 + 1e-12).all().all()

    def test_no_short_clips_negative_positions(self):
        prices = _make_prices(symbols=("A", "B"))
        signals = pd.DataFrame({"A": -1.0, "B": 1.0}, index=prices.index)
        cfg = _make_config(allow_short=False)
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        assert (res.positions >= -1e-12).all().all()

    def test_shorts_allowed_when_configured(self):
        prices = _make_prices(symbols=("A", "B"))
        signals = pd.DataFrame({"A": -0.5, "B": 0.5}, index=prices.index)
        cfg = _make_config(allow_short=True, max_leverage=1.0)
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        assert np.allclose(res.positions["A"].values, -0.5)
        assert np.allclose(res.positions["B"].values, 0.5)


# ============================================================
# Look-ahead safety
# ============================================================
class TestLookAheadSafety:
    def test_signal_earns_from_next_period(self):
        """Position established on day 0 must earn the day-1 return,
        not the day-0 return (engine applies signals.shift(1))."""
        prices = _make_prices(symbols=("A",))
        signals = pd.DataFrame({"A": 0.0}, index=prices.index)
        signals.iloc[0] = 1.0
        cfg = _make_config()  # zero costs
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        asset_ret = prices["A"].pct_change().fillna(0)
        assert res.returns.iloc[0] == pytest.approx(0.0)  # day 0: no exposure yet
        assert res.returns.iloc[1] == pytest.approx(asset_ret.iloc[1])

    def test_flat_signals_give_zero_returns(self):
        prices = _make_prices(symbols=("A", "B"))
        signals = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert np.allclose(res.returns.values, 0.0)
        assert np.allclose(res.equity_curve.values, 1_000_000.0)


# ============================================================
# Returns / equity / trades
# ============================================================
class TestReturnsAndTrades:
    def test_buy_and_hold_matches_asset_returns(self):
        prices = _make_prices(symbols=("A",))
        signals = pd.DataFrame(1.0, index=prices.index, columns=prices.columns)
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        asset_ret = prices["A"].pct_change().fillna(0)
        assert np.allclose(res.returns.values, asset_ret.values, atol=1e-12)

    def test_trade_extraction_counts_position_changes(self):
        prices = _make_prices(symbols=("A",))
        # NaN between target-weight changes: the engine ffill's signals,
        # so the position holds until the next explicit target weight.
        signals = pd.DataFrame({"A": np.nan}, index=prices.index)
        signals.iloc[0] = 1.0
        signals.iloc[50] = 0.0  # exit
        signals.iloc[70] = 0.5  # re-enter half
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        # nonzero position changes: day 0 (1.0), day 50 (-1.0), day 70 (+0.5)
        assert len(res.trades) == 3
        assert list(res.trades["side"]) == ["buy", "sell", "buy"]
        # position holds at 0.5 after day 70 (ffill)
        assert np.allclose(res.positions["A"].iloc[70:].values, 0.5)

    def test_equity_curve_compounds_net_returns(self):
        prices = _make_prices(symbols=("A",))
        signals = pd.DataFrame(1.0, index=prices.index, columns=prices.columns)
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        expected = 1_000_000.0 * (1 + res.returns).cumprod()
        assert np.allclose(res.equity_curve.values, expected.values, rtol=1e-10)

    def test_result_contains_all_fields(self):
        prices = _make_prices(symbols=("A",))
        signals = pd.DataFrame(1.0, index=prices.index, columns=prices.columns)
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert isinstance(res, BacktestResult)
        assert isinstance(res.equity_curve, pd.Series)
        assert isinstance(res.returns, pd.Series)
        assert isinstance(res.positions, pd.DataFrame)
        assert isinstance(res.trades, pd.DataFrame)
        assert isinstance(res.metrics, dict)
        assert "sharpe" in res.metrics and "max_drawdown" in res.metrics


# ============================================================
# Metrics
# ============================================================
class TestMetrics:
    def test_sharpe_of_zero_returns_is_zero(self):
        prices = _make_prices(symbols=("A",))
        signals = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert res.metrics["sharpe"] == 0.0

    def test_positive_sharpe_for_trending_asset(self):
        rng = np.random.default_rng(3)
        index = pd.bdate_range("2020-01-01", periods=252)
        prices = pd.DataFrame({"A": np.cumsum(rng.normal(0.001, 0.005, 252)) + 100.0}, index=index)
        signals = pd.DataFrame(1.0, index=index, columns=["A"])
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert res.metrics["sharpe"] > 0

    def test_max_drawdown_known_series(self):
        # Build prices with a known -20% peak-to-trough path.
        index = pd.bdate_range("2020-01-01", periods=5)
        # prices: 100 -> 120 (peak) -> 96 (-20% from peak)
        prices = pd.DataFrame({"A": [100.0, 110.0, 120.0, 108.0, 96.0]}, index=index)
        signals = pd.DataFrame(1.0, index=index, columns=["A"])
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert res.metrics["max_drawdown"] == pytest.approx(-0.20, abs=1e-9)

    def test_profit_factor_all_gains_is_inf(self):
        rng = np.random.default_rng(5)
        index = pd.bdate_range("2020-01-01", periods=100)
        prices = pd.DataFrame({"A": np.cumsum(rng.normal(0.002, 0.001, 100)) + 100.0}, index=index)
        signals = pd.DataFrame(1.0, index=index, columns=["A"])
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert res.metrics["profit_factor"] == np.inf

    def test_sortino_uses_downside_deviation_not_loss_std(self):
        """Regression: the Sortino denominator must be the *downside
        deviation* sqrt(mean(min(0, r - target)^2)), not the standard
        deviation of the negative-returns subset. The two differ whenever
        the series contains zero or positive months, because the loss-subset
        std ignores those observations entirely while the downside
        deviation counts a 0 shortfall for each one (raising the
        denominator and lowering the ratio). The prior implementation used
        `returns[returns < 0].std()`, which understated downside risk and
        inflated the Sortino ratio.
        """
        rng = np.random.default_rng(11)
        n = 252
        # Mix of gains, losses, and zeros so the two denominators differ.
        base = rng.normal(0.0004, 0.01, n)
        base[::5] = 0.0  # every 5th month is flat -> 0 shortfall
        index = pd.bdate_range("2020-01-01", periods=n)
        prices = pd.DataFrame({"A": 100.0 * np.exp(np.cumsum(base))}, index=index)
        signals = pd.DataFrame(1.0, index=index, columns=["A"])
        res = run_backtest(prices=prices, signals=signals, config=_make_config())

        # The engine reports *net* returns (after zero-cost subtraction here),
        # so compute the expected Sortino from the actual returned series.
        returns = res.returns.values
        ann_factor = 252
        target = 0.0  # risk_free = 0.0 in _make_config
        shortfall = np.minimum(0, returns - target)
        downside_dev = np.sqrt(np.mean(shortfall**2))
        loss_std = returns[returns < 0].std()
        expected = returns.mean() / downside_dev * np.sqrt(ann_factor)

        assert downside_dev > 0
        assert downside_dev != pytest.approx(loss_std, rel=1e-6)
        assert res.metrics["sortino"] == pytest.approx(expected, rel=1e-9)

    def test_sortino_zero_when_no_downside(self):
        """All-positive returns => downside deviation 0 => Sortino 0."""
        rng = np.random.default_rng(7)
        index = pd.bdate_range("2020-01-01", periods=100)
        prices = pd.DataFrame(
            {"A": np.cumsum(np.abs(rng.normal(0.002, 0.001, 100))) + 100.0},
            index=index,
        )
        signals = pd.DataFrame(1.0, index=index, columns=["A"])
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert res.metrics["sortino"] == 0.0

    @pytest.mark.parametrize("non_finite", [np.inf, -np.inf, np.nan])
    def test_sortino_is_zero_for_a_non_finite_return_series(self, non_finite):
        """A return series carrying an `inf`, `-inf` or `nan` bar must not
        break the engine's Sortino.

        The guard was `downside_dev > 0`, the same unordered-comparison
        defect H62 found in `sharpe_ratio` one guard up: a non-finite
        downside deviation (the series carries an `inf`, a `-inf` or a
        `nan` -- the H58/H61/H62 input class, reachable whenever a runner
        builds a return series from `prices.pct_change()` and a price
        crosses zero or a roll gap is unbounded) compares unordered, so
        `inf > 0` is True and the old guard did NOT fire. The function then
        divided `excess_returns.mean()` (inf or nan) by an inf downside
        deviation and emitted `nan`, while the engine's own Sharpe guard
        (``engine.py:414``) fired on the same input and reported ``0.0`` --
        the same silent-void failure, one guard over in the same metric
        block. Both now report 0.0 for every non-finite input. For every
        finite input the arithmetic is bit-identical to before.

        The bar is injected at the metric surface for the same reason the
        negative-gross case is in the agreement contract: a non-finite
        *return* needs a non-finite price, which the fetcher now refuses
        (§H58), so the input reaches the engine only through this test.
        """
        import warnings

        backtester = VectorizedBacktester(_make_config())
        empty_trades = pd.DataFrame(
            columns=["timestamp", "symbol", "side", "weight_change", "price", "cost"]
        )
        returns = pd.Series([0.001] * 9 + [non_finite] + [0.001] * 10)
        equity = (1.0 + returns).cumprod() * 1_000_000.0

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            metrics = backtester._calculate_metrics(returns, equity, empty_trades)

        assert metrics["sortino"] == 0.0

    def test_the_contract_rejects_the_pre_fix_non_finite_sortino_guard(self):
        """Behavioural negative control: the pre-fix `downside_dev > 0` guard
        emits `nan` for a `-inf` return series, which the corrected guard
        rejects.

        A `-inf` bar is the discriminating input: its shortfall is 0, so
        the downside deviation is `inf` (not `nan`), and `inf > 0` is True
        -- the pre-fix guard fires the *wrong* branch and divides an `-inf`
        mean by an `inf` denominator, emitting `nan`. An `inf` bar is not
        discriminating (its shortfall is `-inf`, so the downside deviation
        is `nan` and `nan > 0` is False either way).
        """
        import warnings

        backtester = VectorizedBacktester(_make_config())
        empty_trades = pd.DataFrame(
            columns=["timestamp", "symbol", "side", "weight_change", "price", "cost"]
        )
        returns = pd.Series([0.001] * 9 + [-np.inf] + [0.001] * 10)
        equity = (1.0 + returns).cumprod() * 1_000_000.0

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            metrics = backtester._calculate_metrics(returns, equity, empty_trades)

        assert metrics["sortino"] == 0.0

        # The pre-fix guard fires the wrong branch and emits nan.
        shortfall = np.minimum(0, returns)
        pre_fix_downside_dev = float(np.sqrt(np.mean(shortfall**2)))
        assert np.isinf(pre_fix_downside_dev)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            pre_fix_sortino = float(returns.mean() / pre_fix_downside_dev * np.sqrt(252))
        assert np.isnan(pre_fix_sortino)

    def test_num_trades_metric(self):
        prices = _make_prices(symbols=("A",))
        signals = pd.DataFrame({"A": np.nan}, index=prices.index)
        signals.iloc[0] = 1.0
        signals.iloc[10] = 0.0
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert res.metrics["num_trades"] == 2


# ============================================================
# Futures / crypto cost paths (engine-level smoke tests)
# ============================================================
class TestOtherAssetClasses:
    def test_future_cost_path_runs(self):
        prices = _make_prices(symbols=("ES",))
        signals = pd.DataFrame({"ES": 0.0}, index=prices.index)
        signals.iloc[0] = 1.0
        cfg = _make_config(asset_class=AssetClass.FUTURE, max_leverage=5.0, max_position_size=5.0)
        cfg.cost_model.future_commission_per_contract = 0.50
        cfg.cost_model.future_contract_multiplier = 50.0  # ES multiplier
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        # day-0 cost = weight_change * capital / (price * multiplier) * contract_cost / capital
        # = 1.0 * 1M / (price * 50) * $9.875 / 1M = contract_cost / (price * 50)
        price_0 = prices["ES"].iloc[0]
        contract_cost = 0.50 + (0.25 + 0.5) * 12.50  # $9.875
        expected_cost = contract_cost / (price_0 * 50)
        assert res.returns.iloc[0] == pytest.approx(-expected_cost, abs=1e-12)

    def test_future_cost_path_scales_with_multiplier(self):
        """Cost should be inversely proportional to contract multiplier."""
        prices = _make_prices(symbols=("ES",))
        signals = pd.DataFrame({"ES": 0.0}, index=prices.index)
        signals.iloc[0] = 1.0

        cfg1 = _make_config(asset_class=AssetClass.FUTURE, max_leverage=5.0, max_position_size=5.0)
        cfg1.cost_model.future_commission_per_contract = 0.50
        cfg1.cost_model.future_contract_multiplier = 50.0
        res1 = run_backtest(prices=prices, signals=signals, config=cfg1)

        cfg2 = _make_config(asset_class=AssetClass.FUTURE, max_leverage=5.0, max_position_size=5.0)
        cfg2.cost_model.future_commission_per_contract = 0.50
        cfg2.cost_model.future_contract_multiplier = 100.0  # 2x multiplier -> 1/2 contracts
        res2 = run_backtest(prices=prices, signals=signals, config=cfg2)

        # Double multiplier should halve the cost (and thus halve the negative return)
        assert res2.returns.iloc[0] == pytest.approx(res1.returns.iloc[0] / 2, abs=1e-12)

    def test_future_cost_path_scales_with_weight(self):
        """Cost should scale linearly with position weight change."""
        prices = _make_prices(symbols=("ES",))
        signals = pd.DataFrame({"ES": 0.0}, index=prices.index)
        signals.iloc[0] = 2.0  # 2x weight

        cfg = _make_config(asset_class=AssetClass.FUTURE, max_leverage=5.0, max_position_size=5.0)
        cfg.cost_model.future_commission_per_contract = 0.50
        cfg.cost_model.future_contract_multiplier = 50.0
        res = run_backtest(prices=prices, signals=signals, config=cfg)

        # Compare to 1.0 weight
        prices1 = _make_prices(symbols=("ES",))
        signals1 = pd.DataFrame({"ES": 0.0}, index=prices1.index)
        signals1.iloc[0] = 1.0
        res1 = run_backtest(prices=prices1, signals=signals1, config=cfg)

        assert res.returns.iloc[0] == pytest.approx(2 * res1.returns.iloc[0], abs=1e-12)

    def test_crypto_cost_path_runs(self):
        prices = _make_prices(symbols=("BTC",))
        signals = pd.DataFrame({"BTC": 0.0}, index=prices.index)
        signals.iloc[0] = 1.0
        cfg = _make_config(asset_class=AssetClass.CRYPTO, max_leverage=5.0, max_position_size=5.0)
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        # default crypto cost: 5 + 2 + 0 = 7 bps
        assert res.returns.iloc[0] == pytest.approx(-7.0 / 10_000, abs=1e-12)

    def test_future_cost_with_per_symbol_specs(self):
        """Per-symbol futures specs override global defaults."""
        prices = _make_prices(symbols=("ES",))
        signals = pd.DataFrame({"ES": 0.0}, index=prices.index)
        signals.iloc[0] = 1.0
        cfg = _make_config(asset_class=AssetClass.FUTURE, max_leverage=5.0, max_position_size=5.0)
        cfg.cost_model.futures_specs = {
            "ES": {
                "multiplier": 100.0,
                "tick_value": 25.0,
                "spread_ticks": 0.25,
                "slippage_ticks": 0.5,
                "commission": 1.0,
            }
        }
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        price_es = prices["ES"].iloc[0]
        expected_es = (1.0 + (0.25 + 0.5) * 25.0) / (price_es * 100.0)
        assert res.returns.iloc[0] == pytest.approx(-expected_es, abs=1e-12)


def test_volumes_and_adv_paths():
    """Test when volumes provided and ADV provided in various forms."""
    np.random.seed(123)
    idx = pd.date_range("2020-01-01", periods=50, freq="D")
    prices = pd.DataFrame({"AAPL": np.cumsum(np.random.randn(50) * 0.01) + 100}, index=idx)
    signals = pd.DataFrame({"AAPL": 0.0}, index=idx)
    signals.iloc[5] = 0.5
    volumes = pd.DataFrame({"AAPL": 1000000}, index=idx)
    adv = pd.Series({"AAPL": 2000000})
    cfg = _make_config(asset_class=AssetClass.EQUITY, max_leverage=2.0, max_position_size=2.0)
    res = run_backtest(prices=prices, signals=signals, volumes=volumes, adv=adv, config=cfg)
    assert res is not None


def test_adv_series_contains_symbol():
    np.random.seed(123)
    idx = pd.date_range("2020-01-01", periods=30, freq="D")
    prices = pd.DataFrame({"A": np.cumsum(np.random.randn(30) * 0.01) + 100}, index=idx)
    signals = pd.DataFrame({"A": 0.0}, index=idx)
    signals.iloc[2] = 1.0
    adv = pd.Series({"A": 1000000})
    cfg = _make_config(asset_class=AssetClass.EQUITY)
    res = run_backtest(prices=prices, signals=signals, adv=adv, config=cfg)
    assert res.returns.iloc[2] <= 0


def test_adv_zero_skips_impact():
    np.random.seed(123)
    idx = pd.date_range("2020-01-01", periods=30, freq="D")
    prices = pd.DataFrame({"A": np.cumsum(np.random.randn(30) * 0.01) + 100}, index=idx)
    signals = pd.DataFrame({"A": 0.0}, index=idx)
    signals.iloc[2] = 1.0
    adv = pd.Series({"A": 0.0})
    cfg = _make_config(asset_class=AssetClass.EQUITY)
    res = run_backtest(prices=prices, signals=signals, adv=adv, config=cfg)
    assert res is not None


def test_crypto_also_uses_weight_changes():
    np.random.seed(123)
    idx = pd.date_range("2020-01-01", periods=40, freq="D")
    prices = pd.DataFrame({"BTC": np.cumsum(np.random.randn(40) * 0.01) + 20000}, index=idx)
    signals = pd.DataFrame({"BTC": 0.0}, index=idx)
    signals.iloc[3] = 0.3
    cfg = _make_config(asset_class=AssetClass.CRYPTO)
    res = run_backtest(prices=prices, signals=signals, config=cfg)
    assert res.returns.iloc[3] < 0


def test_unknown_asset_class_zero_costs():
    """The cost-model fallback for an unrecognised asset class must be a
    no-op (zero costs), so a misconfigured asset class degrades to a
    frictionless backtest rather than crashing."""
    prices = _make_prices(symbols=("A",))
    signals = pd.DataFrame({"A": 0.0}, index=prices.index)
    signals.iloc[0] = 1.0
    cfg = _make_config()
    # Bypass the Enum by setting an unrecognised string directly.
    cfg.asset_class = "unknown"  # type: ignore[assignment]
    res = run_backtest(prices=prices, signals=signals, config=cfg)
    # Zero-cost fallback must match the zero-cost equity path exactly.
    cfg_ref = _make_config()  # equity with zero commission/spread/impact
    res_ref = run_backtest(prices=prices, signals=signals, config=cfg_ref)
    assert np.allclose(res.returns.values, res_ref.returns.values, atol=1e-12)


# ============================================================
# Empty / degenerate input (H71)
# ============================================================
class TestEmptyPanelHandling:
    """An empty price/signal panel must not crash the engine.

    The fetcher's documented "no data" path returns an empty DataFrame per
    symbol (fetcher.py:196), and a runner that passes every symbol through
    the engine (run_ts_momentum_experiment.py) hands that empty panel
    straight here, so the crash is reachable from a live data failure, not
    just from a synthetic test fixture. The engine must degrade to the same
    boundary values ``validate_strategy`` returns for an empty return
    series, so the cross-module contract holds on this input too.
    """

    @pytest.mark.parametrize(
        "prices,signals",
        [
            # Completely empty: no rows and no columns.
            (pd.DataFrame(columns=["ES"]), pd.DataFrame(columns=["ES"])),
            # Empty rows with columns.
            (
                pd.DataFrame(columns=["ES"], index=pd.DatetimeIndex([])),
                pd.DataFrame(0.0, index=pd.DatetimeIndex([]), columns=["ES"]),
            ),
            # Mismatched: prices empty, signals carries bars.
            (
                pd.DataFrame(columns=["ES"], index=pd.DatetimeIndex([])),
                pd.DataFrame(0.0, index=pd.bdate_range("2020-01-01", periods=5), columns=["ES"]),
            ),
        ],
    )
    def test_empty_panel_does_not_crash(self, prices, signals):
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert isinstance(res, BacktestResult)
        assert len(res.returns) == 0
        assert len(res.trades) == 0

    def test_empty_panel_returns_boundary_metrics(self):
        prices = pd.DataFrame(columns=["ES"])
        signals = pd.DataFrame(columns=["ES"])
        res = run_backtest(prices=prices, signals=signals, config=_make_config())

        # Every shared metric is a boundary value, matching
        # validate_strategy's empty-series guard (statistics.py:759).
        assert res.metrics["total_return"] == 0.0
        assert res.metrics["annualized_return"] == 0.0
        assert res.metrics["annualized_volatility"] == 0.0
        assert res.metrics["sharpe"] == 0.0
        assert res.metrics["sortino"] == 0.0
        assert res.metrics["max_drawdown"] == 0.0
        assert res.metrics["max_drawdown_duration"] == 0
        assert res.metrics["profit_factor"] == 1.0
        assert res.metrics["num_trades"] == 0
        assert res.metrics["avg_trade_cost"] == 0.0
        assert res.metrics["calmar"] == np.inf

    def test_empty_panel_agrees_with_validate_strategy(self):
        """Cross-module agreement must hold on the empty panel too."""
        from qtr.validation.statistics import validate_strategy

        prices = pd.DataFrame(columns=["ES"])
        signals = pd.DataFrame(columns=["ES"])
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        validation = validate_strategy(res.returns, res.trades, {})

        for metric in (
            "total_return",
            "annualized_return",
            "annualized_volatility",
            "sharpe",
            "max_drawdown",
            "profit_factor",
        ):
            assert metric in res.metrics, f"engine missing {metric}"
            assert metric in validation, f"validate_strategy missing {metric}"
            assert res.metrics[metric] == validation[metric], (
                f"{metric} disagrees: engine={res.metrics[metric]!r}, "
                f"validate_strategy={validation[metric]!r}"
            )

    def test_all_nan_column_dropped_with_warning(self):
        """A symbol with no valid price data must be dropped, not silently zeroed.

        Previously an all-NaN column produced 0.0 returns (via fillna) and a
        zero-weight position (via ffill), silently losing the runner's intent to
        trade that symbol. The fix drops the column from both prices and signals
        and emits a warning so the failure is visible.
        """
        from io import StringIO

        from loguru import logger

        idx = pd.bdate_range("2020-01-01", periods=10)
        prices = pd.DataFrame(
            {
                "GOOD": np.arange(100, 110, dtype=float),
                "BAD": np.nan,
            },
            index=idx,
        )
        signals = pd.DataFrame(
            {
                "GOOD": 1.0,
                "BAD": 1.0,
            },
            index=idx,
        )

        # Capture the warning log
        log_stream = StringIO()
        handler_id = logger.add(log_stream, level="WARNING", format="{message}")

        try:
            res = run_backtest(prices=prices, signals=signals, config=_make_config())
        finally:
            logger.remove(handler_id)

        # The BAD column should be dropped, leaving only GOOD
        assert "BAD" not in res.trades["symbol"].values
        assert "GOOD" in res.trades["symbol"].values

        # Warning should be emitted
        log_output = log_stream.getvalue()
        assert "Dropping 1 symbol(s) with no valid price data" in log_output
        assert "BAD" in log_output

        # Returns should reflect only GOOD (full weight, not 0.5)
        # Initial weight on GOOD was 1.0, not 0.5 (since BAD is dropped)
        assert res.trades.iloc[0]["weight_change"] == 1.0
        assert res.trades.iloc[0]["symbol"] == "GOOD"


class TestTimeBasisAlignment:
    """Incompatible time bases must fail closed, not silently flatten the book.

    ``run_backtest`` aligns prices and signals with ``reindex``. A tz-aware
    index and a tz-naive index do not match, so the aligned frame is all-NaN
    and ``ffill().fillna(0.0)`` turns it into zero exposure -- a silent
    no-trade. The naive panel carries no offset, so there is no correct way to
    pick one; the mixed case raises instead. The same holds when one side is a
    DatetimeIndex and the other a non-datetime index (RangeIndex/PeriodIndex):
    they share no labels, so the alignment silently empties the book.
    Both-naive and both-tz-aware (pandas aligns instants across zones) must
    keep working, as must two non-datetime indexes of the same kind.
    """

    @staticmethod
    def _panels(tz: str | None) -> tuple[pd.DataFrame, pd.DataFrame]:
        prices = _make_prices(n=60, seed=7)
        signals = (prices > prices.rolling(5).mean()).astype(float)
        if tz is not None:
            prices.index = prices.index.tz_localize(tz)
            signals.index = signals.index.tz_localize(tz)
        return prices, signals

    def test_tz_aware_prices_with_naive_signals_fails_closed(self):
        prices, signals = self._panels("UTC")
        with pytest.raises(ValueError, match="time basis"):
            run_backtest(prices, signals.tz_localize(None), _make_config())

    def test_naive_prices_with_tz_aware_signals_fails_closed(self):
        prices, signals = self._panels("UTC")
        with pytest.raises(ValueError, match="time basis"):
            run_backtest(prices.tz_localize(None), signals, _make_config())

    def test_tz_aware_different_zones_same_instants_align(self):
        prices, signals = self._panels("UTC")
        expected = run_backtest(
            prices.tz_localize(None), signals.tz_localize(None), _make_config()
        ).metrics["total_return"]
        # Same instants, different labels: pandas must align by instant.
        signals.index = signals.index.tz_convert("America/New_York")
        res = run_backtest(prices, signals, _make_config())
        assert res.metrics["total_return"] == pytest.approx(expected)
        assert len(res.trades) > 0

    def test_tz_aware_same_zone_is_unchanged(self):
        prices, signals = self._panels("America/New_York")
        expected = run_backtest(
            prices.tz_localize(None), signals.tz_localize(None), _make_config()
        ).metrics["total_return"]
        res = run_backtest(prices, signals, _make_config())
        assert res.metrics["total_return"] == pytest.approx(expected)
        assert res.equity_curve.index.tz is not None
        assert str(res.equity_curve.index.tz) == "America/New_York"

    def test_non_datetime_index_skips_time_basis_check(self):
        prices = pd.DataFrame(
            {"A": [100.0, 101.0, 102.0, 103.0, 104.0, 105.0]},
            index=pd.RangeIndex(6),
        )
        signals = pd.DataFrame({"A": [0.0, 1.0, 1.0, 0.0, 0.0, 0.0]}, index=pd.RangeIndex(6))
        dt_index = pd.date_range("2020-01-01", periods=6, freq="D")
        expected = run_backtest(
            pd.DataFrame({"A": prices["A"].to_numpy()}, index=dt_index),
            pd.DataFrame({"A": signals["A"].to_numpy()}, index=dt_index),
            _make_config(),
        ).metrics["total_return"]
        res = run_backtest(prices, signals, _make_config())
        assert res.metrics["total_return"] == pytest.approx(expected)
        assert len(res.trades) == 2

    @staticmethod
    def _single_symbol_panels(price_index, signal_index) -> tuple[pd.DataFrame, pd.DataFrame]:
        prices = pd.DataFrame({"A": [100.0, 101.0, 102.0, 103.0, 104.0, 105.0]}, index=price_index)
        signals = pd.DataFrame({"A": [0.0, 1.0, 1.0, 0.0, 0.0, 0.0]}, index=signal_index)
        return prices, signals

    def test_rangeindex_prices_with_datetime_signals_fails_closed(self):
        prices, signals = self._single_symbol_panels(
            pd.RangeIndex(6), pd.date_range("2020-01-01", periods=6, freq="D")
        )
        with pytest.raises(ValueError, match="time basis"):
            run_backtest(prices, signals, _make_config())

    def test_datetime_prices_with_rangeindex_signals_fails_closed(self):
        prices, signals = self._single_symbol_panels(
            pd.date_range("2020-01-01", periods=6, freq="D"), pd.RangeIndex(6)
        )
        with pytest.raises(ValueError, match="time basis"):
            run_backtest(prices, signals, _make_config())

    def test_datetime_prices_with_period_signals_fails_closed(self):
        prices, signals = self._single_symbol_panels(
            pd.date_range("2020-01-01", periods=6, freq="D"),
            pd.period_range("2020-01-01", periods=6, freq="D"),
        )
        with pytest.raises(ValueError, match="time basis"):
            run_backtest(prices, signals, _make_config())


# _total_costs (engine-level cost summation)
# ============================================================
class TestTotalCosts:
    """Direct tests for VectorizedBacktester._total_costs.

    The per-bar charge is the sum of the per-symbol cost breakdown
    (_calculate_costs_by_symbol). _total_costs assembles that sum; it is
    called by run_backtest (engine.py:210) and by _calculate_costs
    (engine.py:242) but has no standalone test of its own. Pin it here.
    """

    def _costs(self, **cols) -> pd.DataFrame:
        """Build a per-symbol cost frame over a fixed index."""
        idx = pd.RangeIndex(5)
        return pd.DataFrame(cols, index=idx)

    def test_empty_frame_returns_zero_series(self):
        """A frame with no symbols yields a zero series on its index."""
        backtester = VectorizedBacktester(_make_config())
        empty = pd.DataFrame(index=pd.RangeIndex(5))
        out = backtester._total_costs(empty)
        assert len(out) == 5
        assert (out == 0.0).all()

    def test_single_symbol_passes_through(self):
        """One column is returned unchanged."""
        backtester = VectorizedBacktester(_make_config())
        col = pd.Series([0.001, 0.002, 0.003, 0.004, 0.005])
        out = backtester._total_costs(self._costs(A=col))
        pd.testing.assert_series_equal(out, col)

    def test_multiple_symbols_sums(self):
        """The charge is the sum of the per-symbol costs."""
        backtester = VectorizedBacktester(_make_config())
        out = backtester._total_costs(
            self._costs(A=pd.Series([0.001] * 5), B=pd.Series([0.002] * 5))
        )
        expected = pd.Series([0.003] * 5)
        pd.testing.assert_series_equal(out, expected)

    def test_zero_values_sum_to_zero(self):
        """All-zero per-symbol costs yield a zero charge."""
        backtester = VectorizedBacktester(_make_config())
        out = backtester._total_costs(
            self._costs(
                A=pd.Series([0.0] * 5),
                B=pd.Series([0.0] * 5),
                C=pd.Series([0.0] * 5),
            )
        )
        assert (out == 0.0).all()

    def test_mixed_signs_sum(self):
        """Negative and positive per-symbol costs net out."""
        backtester = VectorizedBacktester(_make_config())
        out = backtester._total_costs(
            self._costs(
                A=pd.Series([0.001, -0.001, 0.001, -0.001, 0.001]),
                B=pd.Series([-0.001, 0.001, -0.001, 0.001, -0.001]),
            )
        )
        expected = pd.Series([0.0] * 5)
        pd.testing.assert_series_equal(out, expected)

    def test_preserves_index(self):
        """The output index matches the input index."""
        backtester = VectorizedBacktester(_make_config())
        idx = pd.date_range("2020-01-01", periods=5)
        df = pd.DataFrame({"A": pd.Series([0.001] * 5, index=idx)}, index=idx)
        out = backtester._total_costs(df)
        pd.testing.assert_index_equal(out.index, idx)

    def test_empty_like_no_index_returns_empty_series(self):
        """If a frame-like object has no columns and no index attribute, return empty Series."""
        backtester = VectorizedBacktester(_make_config())

        class Dummy:
            empty = True
            shape = (0, 0)

        out = backtester._total_costs(Dummy())
        assert isinstance(out, pd.Series)
        assert out.empty


class TestMaxDrawdownDuration:
    """Direct tests for VectorizedBacktester._max_dd_duration."""

    def test_no_drawdown_returns_zero(self):
        backtester = VectorizedBacktester(_make_config())
        dd = pd.Series([0.0, 0.0, 0.0])
        assert backtester._max_dd_duration(dd) == 0

    def test_single_period_drawdown(self):
        backtester = VectorizedBacktester(_make_config())
        dd = pd.Series([0.0, -0.01, 0.0])
        assert backtester._max_dd_duration(dd) == 1

    def test_longest_streak(self):
        backtester = VectorizedBacktester(_make_config())
        dd = pd.Series([0.0, -0.01, -0.02, -0.01, 0.0, -0.01])
        assert backtester._max_dd_duration(dd) == 3

    def test_all_negative(self):
        backtester = VectorizedBacktester(_make_config())
        dd = pd.Series([-0.01, -0.02, -0.03])
        assert backtester._max_dd_duration(dd) == 3


# ============================================================
# Non-positive price screen
# ============================================================


def _flat_signals(prices: pd.DataFrame) -> pd.DataFrame:
    """A fully-invested buy-and-hold book over the panel's own index."""
    return pd.DataFrame(1.0, index=prices.index, columns=prices.columns)


class TestNonPositivePriceRefused:
    """The engine refuses a panel carrying a non-positive price.

    The engine builds its return series from ``prices.pct_change()``, and a
    zero or negative base makes that percentage undefined: ``0.0 / 0.0`` is
    ``nan`` and ``(100 - (-37.63)) / -37.63`` inverts the sign of the price
    move, so a single bad print becomes a six-hundred-percent single-bar
    return inside the engine. The fetcher refuses such panels at the
    boundary (§H58), but the engine is a public entry point that runners also
    call with synthetic frames, so the screen lives here too and shares the
    fetcher's predicate.
    """

    def _panel_with(self, values, column="close"):
        idx = pd.date_range("2020-01-01", periods=len(values))
        frame = pd.DataFrame({column: values}, index=idx)
        return frame, _flat_signals(frame)

    @pytest.mark.parametrize("value", [0.0, -1.0, -37.630001068115234, -14.0])
    def test_zero_or_negative_price_is_refused(self, value):
        prices, signals = self._panel_with([100.0, value, 100.0, 100.0, 100.0])
        with pytest.raises(ValueError, match="non-positive price"):
            run_backtest(prices=prices, signals=signals, config=_make_config())

    def test_sign_changing_price_is_refused(self):
        # The canonical WTI pathology: a close that crosses zero between two
        # sessions inverts the sign of the next bar's percentage return.
        prices, signals = self._panel_with([18.27, -37.63, 10.01])
        with pytest.raises(ValueError, match="non-positive price"):
            run_backtest(prices=prices, signals=signals, config=_make_config())

    def test_negative_open_and_low_are_screened_too(self):
        # The screen is over every price column, not only the close: the same
        # splice printed -14.0 as the open of the session after the crash.
        idx = pd.date_range("2020-01-01", periods=3)
        prices = pd.DataFrame(
            {
                "open": [100.0, -14.0, 100.0],
                "high": [101.0, 101.0, 101.0],
                "low": [99.0, -16.74, 99.0],
                "close": [100.0, 100.0, 100.0],
            },
            index=idx,
        )
        with pytest.raises(ValueError, match="non-positive price"):
            run_backtest(prices=prices, signals=_flat_signals(prices), config=_make_config())

    def test_wide_panel_screened_column_by_column(self):
        # A wide frame (one column per symbol) is screened over every column,
        # the same way the fetcher screens it.
        idx = pd.date_range("2020-01-01", periods=3)
        prices = pd.DataFrame(
            {"ES=F": [5000.0, 5000.0, 5000.0], "CL=F": [60.0, 0.0, 60.0]},
            index=idx,
        )
        with pytest.raises(ValueError, match="non-positive price"):
            run_backtest(prices=prices, signals=_flat_signals(prices), config=_make_config())

    def test_a_clean_panel_runs_unchanged(self):
        # The screen is a no-op on every panel the record actually contains:
        # a clean panel runs to completion and produces finite metrics.
        prices = _make_prices(n=120, seed=7, symbols=("A",))
        result = run_backtest(prices=prices, signals=_flat_signals(prices), config=_make_config())
        assert np.isfinite(result.metrics["sharpe"])
        assert np.isfinite(result.metrics["annualized_return"])
        assert np.isfinite(result.metrics["max_drawdown"])

    def test_the_screen_is_what_refuses_the_panel(self):
        # Behavioural negative control: with the screen disabled the same
        # zero-price panel runs (and raises a RuntimeWarning under -W error),
        # so the refusal is the guard and not some downstream step.
        import qtr.backtest.engine as engine

        prices, signals = self._panel_with([100.0, 0.0, 100.0, 100.0, 100.0])
        original = engine.non_positive_prices

        def _clean(*args, **kwargs):
            return original(*args, **kwargs)[:0]  # empty frame -> screen off

        engine.non_positive_prices = _clean
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                result = run_backtest(prices=prices, signals=signals, config=_make_config())
            assert np.isfinite(result.metrics["sharpe"])
        finally:
            engine.non_positive_prices = original

    def test_committed_panels_carrying_non_positive_prices_are_the_disclosed_pathology(self):
        # Blast-radius evidence, stated honestly rather than claimed clean:
        # 21 of the committed experiment panels carry a non-positive price,
        # and every one of them is the single §H58 print -- the WTI CL=F
        # close of -37.63 on 2020-04-20 -- the pathology the fetcher's screen
        # exists to refuse. The guard is therefore a no-op on every panel the
        # committed execution paths actually process (the H16 re-derivation's
        # tested window is 2017-2024 and excludes the print), and it refuses
        # exactly the panels §H58 already disclosed. No committed equity
        # curve, metric, gate, threshold, verdict or certified number moves.
        import glob
        import pathlib

        from qtr.data import non_positive_prices

        root = pathlib.Path(__file__).resolve().parent.parent
        panels = sorted(
            glob.glob(str(root / ".experiments" / "**" / "prices.parquet"), recursive=True)
        )
        assert panels, "the committed experiments must contain price panels to test"
        bad = []
        for path in panels:
            prices = pd.read_parquet(path)
            offending = non_positive_prices(prices)
            if len(offending) > 0:
                assert len(offending) == 1, (
                    f"{path}: expected exactly one offending print, got {len(offending)}"
                )
                row = offending.iloc[0]
                assert row["symbol"] == "CL=F", (
                    f"{path}: offending symbol is {row['symbol']!r}, not 'CL=F'"
                )
                assert float(row["price"]) == pytest.approx(-37.630001068115234), (
                    f"{path}: offending price is {row['price']!r}, not the disclosed -37.63"
                )
                assert pd.Timestamp(row["timestamp"]).date().isoformat() == "2020-04-20", (
                    f"{path}: offending timestamp is {row['timestamp']!r}, not 2020-04-20"
                )
                bad.append(path)
        assert len(bad) == 21, f"expected 21 disclosed pathology panels, got {len(bad)}"

    def test_the_screen_can_be_turned_off_explicitly(self):
        # The flag is explicit rather than implicit: a caller that has already
        # screened the panel and recorded the decision passes
        # ``screen_non_positive_prices=False`` and the engine runs the panel
        # through unchanged. The caller, not the engine, owns the decision.
        prices, signals = self._panel_with([100.0, 0.0, 100.0, 100.0, 100.0])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            result = run_backtest(
                prices=prices,
                signals=signals,
                config=_make_config(),
                screen_non_positive_prices=False,
            )
        assert np.isfinite(result.metrics["sharpe"])

    def test_the_default_still_refuses(self):
        # A regression that silently dropped the screen would be caught here:
        # the default is refuse, and the flag must be passed by name so it
        # cannot be lost by a caller that uses ``**kwargs``.
        prices, signals = self._panel_with([100.0, -37.63, 100.0])
        with pytest.raises(ValueError, match="non-positive price"):
            run_backtest(prices=prices, signals=signals, config=_make_config())


# ============================================================
# Fail-closed cost guards (coverage: engine.py defensive branches)
# ============================================================
class TestFailClosedCostGuards:
    """The cost model fails closed to ``0.0`` for every invalid input class.
    Five defensive branches in ``engine.py`` (146, 198, 230, 246, 401) had
    no test, so the 100% coverage gate measured them uncovered. Each guard is
    pinned here with the exact input that takes its branch. The ADV resolver
    ``_adv_for_symbol`` (engine.py:417-438) is the same fail-closed class on
    the market-impact operand and is pinned at the end of this class.
    """

    # ------------------------------------------------- crypto_cost_bps (146)
    def test_crypto_cost_fails_closed_on_non_finite_fee_or_spread(self):
        """A non-finite fee or spread zeroes the whole crypto charge."""
        base = CostModel()
        assert base.crypto_cost_bps() == 7.0  # 5 + 2 + 0

        bad_fee = CostModel(crypto_fee_bps=float("inf"))
        assert bad_fee.crypto_cost_bps() == 0.0

        bad_spread = CostModel(crypto_spread_bps=float("nan"))
        assert bad_spread.crypto_cost_bps() == 0.0

    def test_crypto_cost_negative_scalar_vol_fails_closed_to_zero(self):
        """A negative scalar daily vol fails the whole charge closed to 0.0
        (engine.py:155). Only the Series path clips negatives to zero; the
        scalar path refuses them outright."""
        cm = CostModel(
            crypto_fee_bps=5.0, crypto_spread_bps=2.0, crypto_slippage_bps_per_pct_daily_vol=1.0
        )
        assert cm.crypto_cost_bps(-1.0) == 0.0
        assert cm.crypto_cost_bps(2.0) == 9.0  # 5 + 2 + 2 * 1.0

    def test_crypto_cost_series_non_finite_vol_fails_closed_to_zero(self):
        """A non-finite vol in a Series fails the entire charge closed to 0.0,
        matching the scalar path and the equity/futures cost contracts.
        Previously, non-finite elements propagated through the slippage term."""
        cm = CostModel(
            crypto_fee_bps=5.0, crypto_spread_bps=2.0, crypto_slippage_bps_per_pct_daily_vol=1.0
        )
        import numpy as np
        import pandas as pd

        # nan in any element -> all zeros
        s = pd.Series([1.0, np.nan, 2.0])
        result = cm.crypto_cost_bps(s)
        assert (result == 0.0).all()

        # inf in any element -> all zeros
        s = pd.Series([1.0, np.inf, 2.0])
        result = cm.crypto_cost_bps(s)
        assert (result == 0.0).all()

        # -inf in any element -> all zeros
        s = pd.Series([1.0, -np.inf, 2.0])
        result = cm.crypto_cost_bps(s)
        assert (result == 0.0).all()

        # All finite -> normal calculation (negatives clipped for slippage)
        s = pd.Series([1.0, -1.0, 2.0])
        result = cm.crypto_cost_bps(s)
        expected = pd.Series([8.0, 7.0, 9.0])  # 5+2+1*1, 5+2+1*0, 5+2+1*2
        assert (result == expected).all()

    # ------------------------------------------------- future_cost (198)
    def test_future_cost_fails_closed_on_invalid_components(self):
        """Non-finite commission/tick/spread/slippage -> 0.0. Negative values
        are *not* fail-closed here (only the >= 0.0 guard on commission),
        so they pass through -- that is the documented behaviour, not a
        defect."""
        base = CostModel()
        assert base.future_cost_per_contract() == 9.375  # 0 + (0.25 + 0.5) * 12.5

        assert CostModel(future_commission_per_contract=-1.0).future_cost_per_contract() == 0.0
        assert CostModel(future_tick_value=float("nan")).future_cost_per_contract() == 0.0
        assert CostModel(future_spread_ticks=float("inf")).future_cost_per_contract() == 0.0
        assert CostModel(future_slippage_ticks=float("nan")).future_cost_per_contract() == 0.0

    # ------------------------------------------------- _total_costs (230)
    def test_total_costs_frame_with_no_columns_and_no_index_returns_empty_series(self):
        """A frame-like object with no columns and no index attribute yields
        an empty Series (engine.py:190)."""
        backtester = VectorizedBacktester(_make_config())

        class Bare:
            empty = True
            shape = (0, 0)

        out = backtester._total_costs(Bare())
        assert isinstance(out, pd.Series)
        assert out.empty

    # ------------------------------------------------- _max_dd_duration (198)
    def test_max_dd_duration_on_empty_series(self):
        """An empty drawdown series returns 0 (engine.py:198)."""
        backtester = VectorizedBacktester(_make_config())
        assert backtester._max_dd_duration(pd.Series(dtype=float)) == 0

    # ------------------------------------------------- _calculate_metrics (230)
    def test_calculate_metrics_on_empty_returns_boundary_metrics(self):
        """An empty return series returns the boundary metrics dict
        (engine.py:230). The empty-panel tests exercise run_backtest's
        early return, not this branch, so it is pinned directly."""
        backtester = VectorizedBacktester(_make_config())
        empty_trades = pd.DataFrame(
            columns=["timestamp", "symbol", "side", "weight_change", "price", "cost"]
        )
        metrics = backtester._calculate_metrics(
            pd.Series(dtype=float), pd.Series(dtype=float), empty_trades
        )
        assert metrics["total_return"] == 0.0
        assert metrics["sharpe"] == 0.0
        assert metrics["calmar"] == float("inf")

    # ------------------------------------------------- annualized_vol (246)
    def test_annualized_volatility_is_zero_for_single_bar(self):
        """A one-bar panel has no sample variance; volatility is 0.0."""
        index = pd.bdate_range("2020-01-01", periods=1)
        prices = pd.DataFrame({"A": [100.0]}, index=index)
        signals = pd.DataFrame({"A": [1.0]}, index=index)
        res = run_backtest(prices=prices, signals=signals, config=_make_config())
        assert res.metrics["annualized_volatility"] == 0.0

    # ------------------------------------------------- equity impact (401)
    def test_equity_impact_skips_symbol_with_invalid_adv(self):
        """A non-finite or non-positive ADV for one symbol skips its impact
        row while the other symbol still charges impact."""
        np.random.seed(123)
        idx = pd.date_range("2020-01-01", periods=30, freq="D")
        prices = pd.DataFrame(
            {
                "GOOD": np.cumsum(np.random.randn(30) * 0.01) + 100,
                "BAD": np.cumsum(np.random.randn(30) * 0.01) + 100,
            },
            index=idx,
        )
        signals = pd.DataFrame(0.0, index=idx, columns=prices.columns)
        signals.iloc[5] = 1.0  # only GOOD moves
        adv = pd.Series({"GOOD": 2_000_000.0, "BAD": float("nan")})
        cfg = _make_config(asset_class=AssetClass.EQUITY, max_leverage=2.0, max_position_size=2.0)
        cfg.cost_model.equity_impact_bps_per_pct_adv = 10.0
        res = run_backtest(prices=prices, signals=signals, adv=adv, config=cfg)
        # The GOOD impact row charges; the BAD row is skipped (branch at
        # engine.py:401). Cost is non-positive and finite.
        assert res.returns.iloc[5] <= 0.0
        assert np.isfinite(res.returns.iloc[5])

    # ------------------------------------------------- _adv_for_symbol (417)
    def test_adv_for_symbol_fails_closed_on_degenerate_adv(self):
        """``_adv_for_symbol`` (engine.py:417-438) is the sibling fail-closed
        guard to the market-impact coefficient: every degenerate ``adv`` shape
        degrades to ``None`` (the symbol's impact charge is skipped) instead
        of crashing out of ``run_backtest`` or charging a bogus impact. The
        happy path returns the finite positive scalar unchanged. Each branch
        is pinned with the exact input that takes it; the non-finite /
        non-positive branch (engine.py:436) is already covered by
        ``test_adv_zero_skips_impact`` and
        ``test_equity_impact_skips_symbol_with_invalid_adv``.
        """
        # Happy path: a per-symbol scalar map returns the float unchanged.
        assert _adv_for_symbol(pd.Series({"A": 2_000_000.0}), "A") == 2_000_000.0
        assert _adv_for_symbol({"A": 1_500_000.0}, "A") == 1_500_000.0

        # adv is None -> None (engine.py:417-418).
        assert _adv_for_symbol(None, "A") is None

        # A DataFrame is a per-symbol panel, not a scalar map -> None
        # (engine.py:419-426). This is the runner-reachable shape: a caller
        # that forgets ``.iloc[-1]`` on the rolling-mean ADV.
        assert _adv_for_symbol(pd.DataFrame({"A": [1e6]}), "A") is None

        # A non-mapping operand (list / scalar / str) has no ``.get`` -> None
        # (engine.py:427-428).
        assert _adv_for_symbol([1e6], "A") is None
        assert _adv_for_symbol(1e6, "A") is None
        assert _adv_for_symbol("1000000", "A") is None

        # The symbol is absent from the map -> None (engine.py:430-431).
        assert _adv_for_symbol(pd.Series({"B": 1e6}), "A") is None
        assert _adv_for_symbol({"B": 1e6}, "A") is None

        # A raw value ``float()`` cannot parse -> None (engine.py:432-435).
        assert _adv_for_symbol({"A": "not-a-number"}, "A") is None
        assert _adv_for_symbol({"A": [1.0, 2.0]}, "A") is None

        # A huge Python int overflows ``float()`` -> None, not OverflowError.
        with pytest.raises(OverflowError):
            float(10**400)
        assert _adv_for_symbol({"A": 10**400}, "A") is None


# ============================================================
# run_backtest config scalars (BacktestConfig / impact coefficient)
# ============================================================
class TestRunBacktestConfigScalarGuards:
    """``initial_capital``/``max_position_size``/``max_leverage`` and the
    separate market-impact coefficient loop in ``run_backtest`` read
    caller-config scalars. The bare ``float()``/``math.isfinite()`` paths
    raised TypeError/OverflowError on non-real shapes (``None``, a quoted
    string, a complex, a ``Decimal``, a huge int) out of a function whose
    contract is the fail-closed boundary already used for non-finite
    values: the empty result for capital, ``0.0`` no-exposure for the
    caps, ``0.0`` (no impact charge) for the coefficient. The fix routes
    all four through ``_finite_non_negative_float``, the helper the
    CostModel methods in the same file already use; valid-domain shapes
    (int/float/numpy scalars, 0-d numeric arrays) are bit-identical.
    """

    _DEGENERATE = [
        "1.0",
        None,
        10**400,
        -(10**400),
        1 + 2j,
        Decimal("1.0"),
        Fraction(1, 1),
        [1.0],
        True,
        np.bool_(True),
        np.array([1.0]),
    ]

    def _panel(self):
        prices = _make_prices(n=10, symbols=("A",))
        signals = pd.DataFrame({"A": 1.0}, index=prices.index)
        return prices, signals

    def test_pre_fix_float_conversion_crashes_on_degenerate_scalars(self):
        with pytest.raises(OverflowError):
            float(10**400)
        with pytest.raises(TypeError):
            float(None)  # type: ignore[arg-type]

    @pytest.mark.parametrize("bad", _DEGENERATE)
    def test_degenerate_initial_capital_fails_closed_to_empty_result(self, bad):
        prices, signals = self._panel()
        res = run_backtest(prices=prices, signals=signals, config=_make_config(initial_capital=bad))
        assert len(res.equity_curve) == 0
        assert res.metrics["total_return"] == 0.0

    @pytest.mark.parametrize("bad", _DEGENERATE)
    def test_degenerate_max_position_size_fails_closed_to_no_exposure(self, bad):
        prices, signals = self._panel()
        res = run_backtest(
            prices=prices, signals=signals, config=_make_config(max_position_size=bad)
        )
        assert len(res.equity_curve) == len(prices)
        assert (res.positions.to_numpy() == 0.0).all()

    @pytest.mark.parametrize("bad", _DEGENERATE)
    def test_degenerate_max_leverage_fails_closed_to_no_exposure(self, bad):
        prices, signals = self._panel()
        res = run_backtest(prices=prices, signals=signals, config=_make_config(max_leverage=bad))
        assert (res.positions.to_numpy() == 0.0).all()

    @pytest.mark.parametrize("bad", _DEGENERATE)
    def test_degenerate_impact_coef_fails_closed_to_no_impact_charge(self, bad):
        prices, signals = self._panel()
        adv = pd.Series({"A": 1_000_000.0})

        def _run(impact):
            cfg = _make_config(
                cost_model=CostModel(
                    equity_commission_bps=0.0,
                    equity_spread_bps=0.0,
                    equity_impact_bps_per_pct_adv=impact,
                ),
                max_position_size=2.0,
                max_leverage=2.0,
            )
            return run_backtest(prices=prices, signals=signals, config=cfg, adv=adv)

        res = _run(bad)
        baseline = _run(0.0)
        assert res.returns.equals(baseline.returns)

    def test_valid_scalar_shapes_are_bit_identical_to_plain_floats(self):
        prices, signals = self._panel()
        adv = pd.Series({"A": 1_000_000.0})

        def _run(**overrides):
            cfg = _make_config(
                cost_model=CostModel(
                    equity_commission_bps=0.0,
                    equity_spread_bps=0.0,
                    equity_impact_bps_per_pct_adv=overrides.pop(
                        "equity_impact_bps_per_pct_adv", 5.0
                    ),
                ),
                **overrides,
            )
            return run_backtest(prices=prices, signals=signals, config=cfg, adv=adv)

        plain = _run(initial_capital=1_000_000.0, max_position_size=1.0, max_leverage=1.0)
        shaped = _run(
            initial_capital=np.int64(1_000_000),
            max_position_size=np.array(1.0),
            max_leverage=np.float64(1.0),
            equity_impact_bps_per_pct_adv=5,
        )
        assert shaped.equity_curve.equals(plain.equity_curve)
        assert shaped.returns.equals(plain.returns)
        assert shaped.metrics == plain.metrics


class TestRunBacktestAllowShortGuard:
    """``allow_short`` was read with a bare ``bool()``: a quoted ``"false"``
    (a YAML/env string loaded into the dataclass) was truthy, permitting
    shorts against the caller's intent, and a non-0-d array raised
    ``ValueError`` on truthiness. The fix routes it through
    ``_allow_short_flag``: degenerate shapes fail closed to ``False``
    (no shorts, the no-exposure boundary); valid flag shapes and finite
    numeric flags are unchanged.
    """

    _DEGENERATE = [
        "false",
        "true",
        "",
        None,
        [True],
        {"allow": True},
        1 + 2j,
        Decimal("1"),
        Fraction(1, 1),
        float("nan"),
        float("inf"),
        float("-inf"),
        10**400,
        np.array([True, False]),
        np.array([1]),
        np.array("true"),
        np.array(float("nan")),
    ]

    _VALID_TRUE = [
        True,
        np.bool_(True),
        1,
        np.int64(1),
        1.0,
        np.float64(1.0),
        np.array(True),
        np.array(1),
    ]

    _VALID_FALSE = [False, np.bool_(False), 0, 0.0, np.array(False), np.array(0)]

    def _panel(self):
        prices = _make_prices(n=10, symbols=("A",))
        signals = pd.DataFrame({"A": -0.5}, index=prices.index)
        return prices, signals

    def test_pre_fix_bool_crashes_or_misreads_degenerate_flags(self):
        assert bool("false") is True
        with pytest.raises(ValueError):
            bool(np.array([True, False]))

    @pytest.mark.parametrize("bad", _DEGENERATE)
    def test_degenerate_allow_short_fails_closed_to_no_shorts(self, bad):
        prices, signals = self._panel()
        res = run_backtest(prices=prices, signals=signals, config=_make_config(allow_short=bad))
        baseline = run_backtest(
            prices=prices, signals=signals, config=_make_config(allow_short=False)
        )
        assert (res.positions.to_numpy() >= 0.0).all()
        assert res.positions.equals(baseline.positions)
        assert res.returns.equals(baseline.returns)

    @pytest.mark.parametrize("good", _VALID_TRUE)
    def test_valid_truthy_allow_short_shapes_still_permit_shorts(self, good):
        prices, signals = self._panel()
        res = run_backtest(prices=prices, signals=signals, config=_make_config(allow_short=good))
        baseline = run_backtest(
            prices=prices, signals=signals, config=_make_config(allow_short=True)
        )
        assert (res.positions.to_numpy() < 0.0).any()
        assert res.positions.equals(baseline.positions)
        assert res.returns.equals(baseline.returns)

    @pytest.mark.parametrize("good", _VALID_FALSE)
    def test_valid_falsy_allow_short_shapes_still_block_shorts(self, good):
        prices, signals = self._panel()
        res = run_backtest(prices=prices, signals=signals, config=_make_config(allow_short=good))
        baseline = run_backtest(
            prices=prices, signals=signals, config=_make_config(allow_short=False)
        )
        assert res.positions.equals(baseline.positions)
        assert res.returns.equals(baseline.returns)


class TestRunBacktestCostModelFallback:
    """``BacktestConfig.cost_model`` was consumed raw: a ``None``/list/string/
    mapping in the field was handed straight to ``CostModel.equity_cost_bps``
    (or ``crypto_cost_bps``/``get_future_contract_multiplier``) and crashed
    with ``AttributeError: 'NoneType' object has no attribute
    'equity_cost_bps'`` out of a function whose contract is a priced result.
    The public API allows the field to be any object (the dataclass does not
    validate it), and a YAML mapping loaded straight into the field is the
    same unusable shape. The fix substitutes the dataclass default
    ``CostModel()`` before any charge computation -- the same absent-cost-model
    path the constructor's default selects -- while a real ``CostModel`` (or
    subclass) is used untouched. Substituting the default is fail-closed:
    a zero-cost model would silently remove every transaction charge, whereas
    the default is the library's intended pricing. Valid configs keep their
    object identity (no replacement), so the clean path is bit-identical.
    """

    _NON_COST_MODELS = [
        None,
        {},
        ["equity"],
        "equity",
        5,
        3.14,
        True,
        Decimal("2"),
        Fraction(1, 1),
        [1.0],
        np.array(5),
    ]

    def _panel(self):
        prices = _make_prices(n=10, symbols=("A",))
        signals = pd.DataFrame({"A": 1.0}, index=prices.index)
        return prices, signals

    def test_pre_fix_none_cost_model_crashed_on_the_first_charge(self):
        model = None  # type: ignore[assignment]
        with pytest.raises(AttributeError):
            model.equity_cost_bps()  # type: ignore[attr-defined]

    @pytest.mark.parametrize("bad", _NON_COST_MODELS)
    @pytest.mark.parametrize(
        "asset_class", [AssetClass.EQUITY, AssetClass.FUTURE, AssetClass.CRYPTO]
    )
    def test_non_cost_model_falls_back_to_the_dataclass_default(self, bad, asset_class):
        prices, signals = self._panel()
        res = run_backtest(
            prices=prices,
            signals=signals,
            config=BacktestConfig(asset_class=asset_class, cost_model=bad),
        )
        baseline = run_backtest(
            prices=prices,
            signals=signals,
            config=_make_config(asset_class=asset_class, cost_model=CostModel()),
        )
        assert isinstance(res.config.cost_model, CostModel)
        assert res.positions.equals(baseline.positions)
        assert res.returns.equals(baseline.returns)
        assert res.metrics == baseline.metrics

    def test_valid_cost_model_is_used_without_replacement(self):
        prices, signals = self._panel()
        cfg = _make_config(cost_model=CostModel(equity_commission_bps=1.5))
        res = run_backtest(prices=prices, signals=signals, config=cfg)
        assert res.config is cfg
        assert res.config.cost_model.equity_commission_bps == 1.5
