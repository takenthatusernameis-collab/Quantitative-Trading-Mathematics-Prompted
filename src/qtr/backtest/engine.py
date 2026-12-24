"""Vectorized backtesting engine for QTR.

The engine converts a panel of prices and a panel of position targets into a
net return series, an equity curve, a trade log and a metrics dictionary.

Timing / causality: the engine applies ``signals.shift(1)``, so a position
established at the close of bar ``t`` earns the return from ``t`` to ``t+1``.
Bar 0 therefore earns no return (there is no prior position), which is the
look-ahead safety invariant pinned by ``tests/test_backtest_engine.py``.

Metrics are computed by ``VectorizedBacktester._calculate_metrics`` and are
kept in exact agreement with ``qtr.validation.statistics.validate_strategy``
for every shared metric (total return, annualized return, annualized
volatility, Sharpe, max drawdown, profit factor).  The convention is the
population standard deviation (``ddof=0``) for Sharpe and the sample standard
deviation (``ddof=1``, pandas default) for volatility, matching the committed
record.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any

import numpy as np
import pandas as pd
from loguru import logger

from qtr.data import non_positive_prices


class AssetClass(Enum):
    EQUITY = "equity"
    FUTURE = "future"
    CRYPTO = "crypto"


def _finite_non_negative_float(value: object) -> float | None:
    """Return ``value`` as a float when it is a finite, non-negative real
    cost operand, else ``None`` (fail closed).

    A ``CostModel`` is assembled from caller config (a YAML document loaded
    into the dataclass, per the ``futures_specs`` threat model in
    ``CostModel._as_spec_mapping``), so a cost operand can be a quoted numeric
    string, ``None``, a list, a complex, a ``Decimal``/``Fraction``, a huge
    arbitrary-precision ``int`` (``10**400``, reachable from a YAML integer or
    an env-override ``int()`` parse), a bool, or a non-0-d array. The guards
    these operands fed called ``math.isfinite`` on the raw value (or
    ``float()`` on it first): both raise ``TypeError``/``ValueError``/
    ``OverflowError`` on every one of those shapes -- a crash out of methods
    whose contract is to fail closed to ``0.0`` (reproduced first-hand in
    every operand position of every ``CostModel`` method; a ``Decimal``
    commission additionally crashed downstream in the ``+`` arithmetic).
    ``bool``/``np.bool_`` are rejected for the same reason the validation
    screens reject them: ``True`` is not a cost of 1bp.

    Accepted shapes are exactly those the arithmetic has always handled:
    ``int``/``float``/``np.integer``/``np.floating`` and 0-d numeric ndarrays.
    The ``float()`` conversion is guarded, so a huge ``int`` beyond float
    range fails closed instead of raising ``OverflowError``; representable
    finite non-negative values convert to the identical float the previous
    ``float()`` paths produced (verified: ``2 == 2.0 == np.int64(2) ==
    np.float64(2.0) == np.array(2.0)``), so every valid-domain cost is
    bit-identical. Numeric strings and ``Decimal``/``Fraction`` operands,
    previously accepted only on the ``float()``-converted paths, now fail
    closed -- the same type screen ``qtr.validation.statistics`` and
    ``qtr.strategies.baselines`` apply to their scalar operands.
    """
    if isinstance(value, (bool, np.bool_)):
        return None
    if isinstance(value, np.ndarray):
        if value.ndim != 0 or value.dtype.kind not in "fiu":
            return None
    elif not isinstance(value, (int, float, np.integer, np.floating)):
        return None
    try:
        converted = float(value)
    except (TypeError, OverflowError, ValueError):
        return None
    if not math.isfinite(converted) or converted < 0.0:
        return None
    return converted


def _allow_short_flag(value: object) -> bool:
    """Return ``value`` as a short-sale permission, failing closed to ``False``.

    ``allow_short`` is the remaining ``BacktestConfig`` scalar read with a
    bare ``bool()``: a quoted YAML string (``"false"``) is truthy, so a
    caller who disabled shorts in config got short exposure anyway; a
    non-0-d array raised ``ValueError`` on truthiness; ``nan``/``inf`` and
    huge ints were silently truthy -- all out of the engine's fail-closed
    boundary. Accepted shapes mirror ``_finite_non_negative_float``
    (``bool``/``np.bool_``, ``int``/``float``/``np.integer``/
    ``np.floating`` and 0-d numeric ndarrays -- exactly the shapes
    ``bool()`` handled unambiguously); every other shape, and any
    non-finite numeric, fails closed to ``False`` (no shorts), the
    no-exposure boundary a bad cap already normalizes to. Finite valid
    values are unconverted in effect (``1``/``1.0``/``np.bool_(True)``/
    0-d ``True`` all still permit shorts), so the valid path is
    bit-identical.
    """
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, np.ndarray):
        if value.ndim != 0 or value.dtype.kind not in "biuf":
            return False
    elif not isinstance(value, (int, float, np.integer, np.floating)):
        return False
    try:
        converted = float(value)
    except (TypeError, OverflowError, ValueError):
        return False
    return math.isfinite(converted) and converted != 0.0


def _validated_vol_series(vol: pd.Series) -> pd.Series | None:
    """Return a finite vol series (float64 when conversion was required), or None."""
    if pd.api.types.is_numeric_dtype(vol.dtype):
        if vol.isna().any():
            return None
        if not np.all(np.isfinite(vol)):
            return None
        return vol
    values = vol.to_numpy(dtype=object)
    converted = np.empty(len(values), dtype=float)
    for i, value in enumerate(values):
        if isinstance(value, (bool, np.bool_)):
            return None
        if isinstance(value, np.ndarray):
            if value.ndim != 0 or value.dtype.kind not in "fiu":
                return None
        elif not isinstance(value, (int, float, np.integer, np.floating)):
            return None
        try:
            converted[i] = float(value)
        except (TypeError, OverflowError, ValueError):
            return None
    if not np.all(np.isfinite(converted)):
        return None
    return pd.Series(converted, index=vol.index)


@dataclass
class CostModel:
    """Transaction cost parameters.

    Equity costs are quoted in basis points of the notional weight changed:
    ``cost_fraction_of_capital = weight_delta * cost_bps / 1e4``.  This is
    price-invariant (the original ``weight_delta * price * bps`` bug inflated
    costs by roughly the instrument's price).
    Future costs are quoted per contract (commission plus tick spread /
    slippage valued at the contract tick value).  Crypto costs are quoted in
    basis points of the notional weight changed.
    """

    equity_commission_bps: float = 2.0
    equity_spread_bps: float = 0.0
    equity_impact_bps_per_pct_adv: float = 0.0
    future_commission_per_contract: float = 0.0
    future_contract_multiplier: float = 1.0
    future_tick_value: float = 12.50
    future_spread_ticks: float = 0.25
    future_slippage_ticks: float = 0.50
    crypto_fee_bps: float = 5.0
    crypto_spread_bps: float = 2.0
    crypto_slippage_bps_per_pct_daily_vol: float = 0.0
    futures_specs: dict[str, dict[str, float]] = field(default_factory=dict)

    # ----------------------------------------------------------- equity costs
    def equity_cost_bps(
        self, spread_bps: float | None = None, adv_pct: float | None = None
    ) -> float:
        """Equity cost in basis points of the weight changed.

        ``spread_bps`` defaults to the instance spread; ``adv_pct`` defaults to
        zero (no market impact).  Any invalid (non-finite or negative) input
        fails closed to ``0.0``.
        """
        commission = _finite_non_negative_float(self.equity_commission_bps)
        impact_coef = _finite_non_negative_float(self.equity_impact_bps_per_pct_adv)
        spread = _finite_non_negative_float(
            self.equity_spread_bps if spread_bps is None else spread_bps
        )
        adv_pct = _finite_non_negative_float(0.0 if adv_pct is None else adv_pct)
        # A cost is a *charge*: a negative commission, a negative impact
        # coefficient, a negative spread or a negative ADV participation is a
        # sign error in the caller's intent, not a rebate. The engine SUBTRACTS
        # this quantity from the portfolio return (engine.py:477), so a
        # negative cost is *added* to the return and manufactures P&L out of a
        # misconfiguration -- the same fail-open that
        # ``get_future_contract_multiplier`` and the spread/ADV guards below
        # close. Fail closed to 0.0 on every negative operand. For every
        # finite, non-negative input the arithmetic is bit-identical to before.
        # ``_finite_non_negative_float`` additionally fails closed (``None``)
        # on every non-real operand instead of letting ``math.isfinite`` /
        # ``float()`` raise out of the method.
        if commission is None or impact_coef is None or spread is None or adv_pct is None:
            return 0.0
        # Computed only after the guard: an infinite impact coefficient times a
        # zero ADV participation is ``inf * 0 = nan``, which numpy emits as a
        # RuntimeWarning (fatal under ``-W error``) even though the input is
        # rejected. Validated inputs cannot overflow here.
        impact = impact_coef * adv_pct
        return commission + spread + impact

    # ---------------------------------------------------------- future costs
    @staticmethod
    def _as_spec_mapping(value: object) -> dict:
        """Return ``value`` when it is a mapping, otherwise an empty dict.

        ``futures_specs`` is typed ``dict[str, dict[str, float]]``, but a spec
        entry assembled from untrusted config (a YAML document loaded into a
        ``CostModel``) can hold a list, a scalar or a string where a
        per-symbol parameter mapping is expected. Both consumers index it:
        ``future_cost_per_contract`` does ``specs.get("commission", ...)``
        and ``get_future_contract_multiplier`` does
        ``"multiplier" in self.futures_specs[symbol]``. A non-mapping entry
        therefore raises ``AttributeError``/``TypeError`` out of methods every
        caller treats as returning a float -- a reproduced, runner-reachable
        defect: ``future_cost_per_contract("ES")`` on
        ``futures_specs={"ES": [1, 2, 3]}`` raises
        ``AttributeError: 'list' object has no attribute 'get'`` and
        ``get_future_contract_multiplier("ES")`` on
        ``futures_specs={"ES": 5}`` raises
        ``TypeError: argument of type 'int' is not a container or iterable``
        (and the engine's futures path crashes on both, since it divides by
        this method's return value). This is the same non-mapping class the
        config layer (Cycle 154) and the EDGAR layer (Cycle 155,
        ``insider._as_mapping``) already fail closed on. A mapping is returned
        unchanged; a non-mapping degrades to ``{}``, the same tuple the
        absent-spec path already returns, so a malformed spec falls back to
        the per-symbol defaults rather than aborting the book. For every real
        per-symbol mapping the arithmetic is bit-identical to before.
        """
        return value if isinstance(value, dict) else {}

    def future_cost_per_contract(self, symbol: str | None = None) -> float:
        """Per-contract dollar cost: commission + (spread + slippage) * tick."""
        # The container itself is from the same untrusted config as the
        # entries ``_as_spec_mapping`` screens: a YAML ``futures_specs:``
        # null, list, string or scalar loaded into the dataclass is not a
        # mapping, so ``symbol in self.futures_specs`` raised ``TypeError``
        # (``None``/int/float) or the subscription raised it (a list/string
        # containing the symbol) -- out of a method every caller treats as
        # returning a float, and out of the engine's futures path, which
        # calls this per column (both reproduced first-hand). Degrade a
        # non-dict container to ``{}`` via the same screen, i.e. the
        # absent-spec path: the per-symbol defaults apply. A real dict is
        # returned unchanged, so valid specs are bit-identical.
        specs_by_symbol = self._as_spec_mapping(self.futures_specs)
        if symbol is not None and symbol in specs_by_symbol:
            entry = specs_by_symbol[symbol]
            if not isinstance(entry, dict):
                return 0.0
            specs = entry
        else:
            specs = {}
        commission = _finite_non_negative_float(
            specs.get("commission", self.future_commission_per_contract)
        )
        tick_value = _finite_non_negative_float(specs.get("tick_value", self.future_tick_value))
        spread_ticks = _finite_non_negative_float(
            specs.get("spread_ticks", self.future_spread_ticks)
        )
        slippage_ticks = _finite_non_negative_float(
            specs.get("slippage_ticks", self.future_slippage_ticks)
        )
        # A per-contract cost is a *charge*: a negative commission, tick value,
        # spread or slippage is a sign error in the caller's intent, not a
        # rebate. The engine SUBTRACTS the cost from the return
        # (engine.py:473/477), so a negative per-contract cost is *added* to the
        # return and manufactures P&L out of a misconfigured ``futures_specs``
        # entry (or a negative default). The sibling
        # ``get_future_contract_multiplier`` already fails closed on a negative
        # operand; a negative tick value / spread / slippage must do the same.
        # For every finite, non-negative input the arithmetic is bit-identical.
        # ``_finite_non_negative_float`` additionally fails closed (``None``)
        # on every non-real operand instead of letting ``float()`` raise.
        if (
            commission is None
            or tick_value is None
            or spread_ticks is None
            or slippage_ticks is None
        ):
            return 0.0
        return commission + (spread_ticks + slippage_ticks) * tick_value

    def get_future_contract_multiplier(self, symbol: str | None = None) -> float:
        """Contract multiplier for a symbol, falling back to the default.

        Non-finite or negative multipliers fail closed to ``0.0`` (zero
        contract count, i.e. the symbol cannot be traded).  Zero is a real
        boundary and is returned as-is.
        """
        # Same non-dict-container screen as ``future_cost_per_contract``:
        # a malformed ``futures_specs`` container degrades to ``{}`` (the
        # absent-spec path), so the default multiplier applies instead of
        # a ``TypeError`` out of the membership test / subscription.
        specs_by_symbol = self._as_spec_mapping(self.futures_specs)
        if (
            symbol is not None
            and symbol in specs_by_symbol
            and "multiplier" in self._as_spec_mapping(specs_by_symbol[symbol])
        ):
            raw = self._as_spec_mapping(specs_by_symbol[symbol])["multiplier"]
        else:
            raw = self.future_contract_multiplier
        converted = _finite_non_negative_float(raw)
        if converted is not None:
            return converted
        return 0.0

    # ----------------------------------------------------------- crypto costs
    def crypto_cost_bps(self, daily_vol_pct: float | pd.Series | None = None) -> float | pd.Series:
        """Crypto cost in basis points of the weight changed.

        ``fee + spread + slippage * daily_vol_pct``.  A scalar input that is
        non-finite or negative fails closed to ``0.0``.  A Series input is
        processed element-wise: negative rows zero the slippage term (fee and
        spread still apply); any non-finite vol entry fails the whole charge
        closed to ``0.0``; a non-finite fee or spread fails closed to ``0.0``.
        """
        fee = _finite_non_negative_float(self.crypto_fee_bps)
        spread = _finite_non_negative_float(self.crypto_spread_bps)
        slippage = _finite_non_negative_float(self.crypto_slippage_bps_per_pct_daily_vol)
        # Same fail-closed contract as the equity/futures cost paths: a fee,
        # spread or slippage coefficient that is non-finite or negative is not
        # a cost, it is a sign error that the engine would ADD to the return
        # (engine.py:477). Reject the whole cost before any arithmetic so a
        # negative operand cannot manufacture P&L (and an infinite slippage
        # coefficient cannot raise ``invalid value`` on the multiply below).
        # ``_finite_non_negative_float`` additionally fails closed (``None``)
        # on every non-real operand instead of letting ``math.isfinite``
        # raise out of the method.
        if fee is None or spread is None or slippage is None:
            return 0.0
        if daily_vol_pct is None:
            vol = 0.0
        else:
            vol = daily_vol_pct
        if isinstance(vol, pd.Series):
            # Non-finite vol (nan, inf, -inf) in any element fails the entire
            # charge closed to 0.0, matching the scalar path and the
            # equity/futures cost contracts. This prevents non-finite costs
            # from propagating into the engine's return series.
            validated = _validated_vol_series(vol)
            if validated is None:
                return pd.Series(0.0, index=vol.index)
            out = fee + spread + slippage * validated.clip(lower=0.0)
            return out
        vol_value = _finite_non_negative_float(vol)
        if vol_value is None:
            return 0.0
        return fee + spread + slippage * vol_value


@dataclass
class BacktestConfig:
    initial_capital: float = 1_000_000.0
    cost_model: CostModel = field(default_factory=CostModel)
    asset_class: AssetClass = AssetClass.EQUITY
    max_position_size: float = 1.0
    max_leverage: float = 1.0
    allow_short: bool = False


@dataclass
class BacktestResult:
    config: BacktestConfig
    equity_curve: pd.Series
    returns: pd.Series
    positions: pd.DataFrame
    trades: pd.DataFrame
    metrics: dict[str, float]


class VectorizedBacktester:
    def __init__(self, config: BacktestConfig):
        self.config = config

    # ------------------------------------------------------------------ costs
    def _total_costs(self, costs: Any) -> pd.Series:
        """Sum per-symbol costs across symbols; empty input -> zero series."""
        if not hasattr(costs, "columns") or len(getattr(costs, "columns", [])) == 0:
            index = getattr(costs, "index", None)
            if index is None:
                return pd.Series(dtype=float)
            return pd.Series(0.0, index=index)
        return costs.sum(axis=1)

    # --------------------------------------------------------------- drawdown
    def _max_dd_duration(self, dd: pd.Series) -> int:
        """Longest consecutive streak of strictly negative drawdown."""
        if len(dd) == 0:
            return 0
        in_dd = dd < 0
        if not bool(in_dd.any()):
            return 0
        groups = (in_dd != in_dd.shift()).cumsum()
        return int(in_dd.groupby(groups).sum().max())

    # --------------------------------------------------------------- metrics
    def _calculate_metrics(
        self, returns: pd.Series | np.ndarray, equity: pd.Series | np.ndarray, trades: pd.DataFrame
    ) -> dict[str, float]:
        from qtr.validation.statistics import sharpe_ratio

        returns = np.asarray(returns, dtype=float)
        equity = np.asarray(equity, dtype=float)
        n = int(returns.shape[0])

        empty = {
            "total_return": 0.0,
            "annualized_return": 0.0,
            "annualized_volatility": 0.0,
            "sharpe": 0.0,
            "sortino": 0.0,
            "max_drawdown": 0.0,
            "max_drawdown_duration": 0,
            "profit_factor": 1.0,
            "num_trades": 0,
            "avg_trade_cost": 0.0,
            "calmar": float("inf"),
        }

        if n == 0:
            return empty

        # Non-finite returns cannot be annualized or compared; fail closed to
        # the same boundary values ``validate_strategy`` reports for this
        # input class, so the cross-module agreement contract holds.
        if not np.all(np.isfinite(returns)):
            return empty

        total_return = float((1.0 + returns).prod() - 1.0)
        gross = 1.0 + total_return
        annualized_return = float(gross ** (252.0 / n) - 1.0) if gross > 0.0 else -1.0
        # Sample standard deviation (ddof=1, pandas convention) matches
        # validate_strategy's annualized volatility exactly.
        if n > 1:
            annualized_volatility = float(np.std(returns, ddof=1) * np.sqrt(252.0))
        else:
            annualized_volatility = 0.0

        sharpe = float(sharpe_ratio(returns))

        shortfall = np.minimum(0.0, returns)
        downside_dev = float(np.sqrt(np.mean(shortfall**2)))
        if np.isfinite(downside_dev) and downside_dev > 1e-15:
            sortino = float(returns.mean() / downside_dev * np.sqrt(252.0))
        else:
            sortino = 0.0

        equity_series = (1.0 + returns).cumprod()
        rolling_max = pd.Series(equity_series).expanding().max().to_numpy()
        safe_max = np.where(rolling_max > 0.0, rolling_max, 1.0)
        drawdown = (equity_series - rolling_max) / safe_max
        max_drawdown = float(drawdown.min()) if drawdown.size > 0 else 0.0
        max_drawdown_duration = self._max_dd_duration(pd.Series(drawdown))

        gross_profit = float(returns[returns > 0].sum())
        gross_loss = float(abs(returns[returns < 0].sum()))
        profit_factor = gross_profit / gross_loss if gross_loss > 0.0 else float("inf")

        n_trades = int(len(trades))
        if n_trades > 0 and "cost" in trades.columns:
            avg_trade_cost = float(trades["cost"].mean())
        else:
            avg_trade_cost = 0.0

        abs_dd = abs(max_drawdown)
        calmar = float(annualized_return / abs_dd) if abs_dd > 1e-15 else float("inf")

        return {
            "total_return": total_return,
            "annualized_return": annualized_return,
            "annualized_volatility": annualized_volatility,
            "sharpe": sharpe,
            "sortino": sortino,
            "max_drawdown": max_drawdown,
            "max_drawdown_duration": float(max_drawdown_duration),
            "profit_factor": profit_factor,
            "num_trades": float(n_trades),
            "avg_trade_cost": avg_trade_cost,
            "calmar": calmar,
        }


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------
def _adv_for_symbol(adv: Any, symbol: str) -> float | None:
    """The ADV (average daily volume) for ``symbol``, as a finite positive scalar.

    ``adv`` is the *second* operand of the market-impact division in
    :func:`run_backtest` (``capital / (price * adv)``), so it is the sibling
    of the coefficient that function already normalizes to ``0.0`` -- and
    the two guards were inconsistent: the coefficient was normalized while
    ``adv`` was read raw through ``adv.get(sym)`` and handed to ``float()``.
    A caller that passes a **DataFrame** (the documented shape of a
    per-symbol volume panel, and the shape every in-tree runner derives its
    ADV from -- ``volumes.rolling(20).mean().iloc[-1]`` is a Series, but a
    caller that forgets ``.iloc[-1]`` or that builds the ADV by indexing a
    frame by label gets a DataFrame) reaches ``float(adv_sym)`` with a
    one-row, one-column Series and crashes out of a function every caller
    treats as returning a result:

    * ``adv = pd.DataFrame({"AAPL": [1e6]})`` -> ``adv.get("AAPL")`` is the
      Series ``1    1e6\nName: AAPL`` and ``float(series)`` raises
      ``TypeError: must be real number, not Series`` (reproduced);
    * a scalar ``adv`` (an ``int``/``float``) has no ``.get`` and is
      already rejected by the ``hasattr(adv, "get")`` test the impact loop
      used to carry, which silently skipped the impact loop for every
      symbol -- the same fail-open as a missing symbol, but reached through
      a different shape;
    * a non-finite or non-positive ADV is a fact about the symbol (no
      volume, an impossible volume), and the existing per-symbol guard
      already skips it, so it is left to that guard rather than
      re-implemented here.

    The valid input is a mapping of symbol -> finite positive scalar (a
    ``pd.Series`` indexed by symbol, or a plain ``dict``). A DataFrame is
    the degenerate shape this guard exists for: it is *not* a per-symbol
    scalar map, it is a per-symbol *panel*, and reading one symbol off it
    returns a Series rather than a number. A list, a scalar or a string is
    the same non-mapping class the CostModel / EDGAR / config layers
    already fail closed on. All degrade to ``None`` (the symbol's impact
    charge is skipped), so a bad operand can only ever *remove* the impact
    charge for that symbol, never invert or blow it up. For every valid
    per-symbol scalar the value is returned unchanged and the arithmetic
    is bit-identical to before. See tests/test_backtest_engine.py.
    """
    if adv is None:
        return None
    if isinstance(adv, pd.DataFrame):
        # A frame is not a per-symbol scalar map. ``adv.get(sym)`` on a
        # one-column frame returns a Series, and ``float(series)`` raises;
        # a multi-column frame returns a Series of one row per column.
        # Either way the operand is not a number. Degrade to the
        # absent-symbol tuple rather than crashing or, worse, indexing
        # ``adv[sym]`` (a column) and treating that column as a scalar.
        return None
    if not hasattr(adv, "get"):
        return None
    raw = adv.get(symbol)
    if raw is None:
        return None
    try:
        value = float(raw)
    except (TypeError, OverflowError, ValueError):
        return None
    if not math.isfinite(value) or value <= 0.0:
        return None
    return value


def run_backtest(
    prices: pd.DataFrame,
    signals: pd.DataFrame,
    config: BacktestConfig,
    volumes: pd.DataFrame | None = None,
    adv: pd.Series | pd.DataFrame | dict[str, float] | None = None,
    screen_non_positive_prices: bool = True,
) -> BacktestResult:
    cfg: BacktestConfig = config
    # ``cost_model`` is the last ``BacktestConfig`` operand read without a
    # container screen: a bare ``cfg.cost_model`` handed to
    # ``CostModel.equity_cost_bps``/``crypto_cost_bps``/``get_future_contract_multiplier``
    # crashed with AttributeError on ``None``/a list/a string/a mapping (a
    # public-API construction such as ``BacktestConfig(cost_model=None)``, or a
    # mapping loaded straight into the field; the runners construct the default
    # and assign its scalar fields, so this is the public-API path). Fail closed
    # to the dataclass default ``CostModel()`` -- the same absent-cost-model
    # path the constructor's default selects -- instead of crashing on the first
    # charge computation. Substituting the default is fail-closed here: a
    # zero-cost model would silently remove every transaction charge, whereas
    # the dataclass default is the library's own intended pricing. A real
    # ``CostModel`` (including subclasses) is used unchanged, so the valid path
    # is bit-identical and the caller's config object is not mutated when it
    # already carries a cost model.
    if not isinstance(cfg.cost_model, CostModel):
        cfg = replace(cfg, cost_model=CostModel())
    # ``initial_capital`` is the same caller-config scalar class
    # ``_finite_non_negative_float`` screens for the CostModel: a bare
    # ``float(cfg.initial_capital)`` raised TypeError/OverflowError on a
    # None/str/complex/list/huge-int config value (reproduced first-hand)
    # out of a function whose contract is the empty result for a
    # non-finite or non-positive capital. Route it through that helper
    # (None -> 0.0 -> the empty-result check below); representable finite
    # values convert to the identical float, so the valid path is
    # bit-identical.
    capital = _finite_non_negative_float(cfg.initial_capital)
    if capital is None:
        capital = 0.0

    empty_result = BacktestResult(
        config=cfg,
        equity_curve=pd.Series(dtype=float),
        returns=pd.Series(dtype=float),
        positions=pd.DataFrame(),
        trades=pd.DataFrame(
            columns=["timestamp", "symbol", "side", "weight_change", "price", "cost"]
        ),
        metrics={
            "total_return": 0.0,
            "annualized_return": 0.0,
            "annualized_volatility": 0.0,
            "sharpe": 0.0,
            "sortino": 0.0,
            "max_drawdown": 0.0,
            "max_drawdown_duration": 0.0,
            "profit_factor": 1.0,
            "num_trades": 0.0,
            "avg_trade_cost": 0.0,
            "calmar": float("inf"),
        },
    )

    if not math.isfinite(capital) or capital <= 0.0:
        return empty_result

    if screen_non_positive_prices:
        bad = non_positive_prices(prices)
        if len(bad) > 0:
            first = bad.iloc[0]
            raise ValueError(
                f"non-positive price {first['price']!r} for {first['symbol']} "
                f"on {first['timestamp']}; a percentage return from a "
                "non-positive price base is undefined"
            )

    if (
        prices is None
        or len(prices) == 0
        or len(prices.columns) == 0
        or signals is None
        or len(signals) == 0
    ):
        return empty_result

    # A duplicated index label makes every ``prices.loc[ts, sym]`` in the trade
    # log return a Series (the crash) and makes ``signals.reindex`` refuse to
    # align at all.  A duplicated bar is reachable from the documented pipeline:
    # an overlapping vendor window or a cache entry written before dedup.  Every
    # fetch path now guards it -- ``fetch_ccxt``, ``fetch_yahoo``/``fetch_futures``
    # and the cached read path (``_standardize_cached_index``) all apply
    # ``~duplicated(keep="first").sort_index()`` -- so this is defense in depth:
    # a caller that assembles a panel outside the fetcher still cannot crash or
    # silently double-count a bar.  A unique index is a no-op, so the clean path
    # is bit-identical.
    #
    # A unique-but-UNSORTED ``DatetimeIndex`` is the same index-canonicalization
    # class and is just as reachable: the fetch paths sort, but a caller that
    # assembles a panel outside the fetcher (a reversed slice, an out-of-order
    # concatenation, a frame built from an unsorted source) hands the engine a
    # frame whose rows are not in chronological order. ``prices.pct_change()``
    # compounds returns in *storage* order, so a descending panel silently
    # produces the time-reversed return series (measured: a 6-bar ascending
    # panel returned +4.98% while the same bars in descending order returned
    # -4.78%) and the trade log is emitted newest-first -- a wrong answer, not a
    # crash, which is exactly the silent-corruption class this block exists to
    # close. Canonicalize a non-monotonic DatetimeIndex (keep-first on a
    # duplicated label, then sort) so the engine always compounds returns
    # chronologically. A sorted (or non-datetime) index is a no-op, so the clean
    # path is bit-identical.
    if prices.index.has_duplicates or (
        isinstance(prices.index, pd.DatetimeIndex) and not prices.index.is_monotonic_increasing
    ):
        prices = prices[~prices.index.duplicated(keep="first")].sort_index()
    if signals.index.has_duplicates:
        signals = signals[~signals.index.duplicated(keep="first")].sort_index()

    # The same duplicate-label class exists on the column axis. A panel built
    # with ``pd.concat(..., axis=1)`` from two frames that share a symbol name
    # (a repeated ticker in a universe, or an overlapping benchmark/universe
    # concatenation) carries a duplicated column, and ``signals.reindex(...,
    # columns=columns)`` refuses to align against one
    # (``ValueError: cannot reindex on an axis with duplicate labels``), while
    # the trade log's ``float(prices.loc[ts, sym])`` returns a Series.  A
    # duplicated label is also reachable through the cached/vendor read path,
    # which the fetch layer does not dedup.  Canonicalize both panels' columns
    # (keep first) so a repeated symbol cannot crash or silently double-count.
    # A unique column set is a no-op, so the clean path is bit-identical.
    if prices.columns.has_duplicates:
        prices = prices.iloc[:, ~prices.columns.duplicated(keep="first")]
    if signals.columns.has_duplicates:
        signals = signals.iloc[:, ~signals.columns.duplicated(keep="first")]

    # A non-finite price (inf, -inf or nan) cannot be the base of a percentage
    # return. A NaN price already fails closed: ``pct_change`` yields NaN on
    # that bar and the ``fillna(0.0)`` below zeroes it, so a NaN price bar
    # earns 0.0 (the contract pinned by ``TestNaNPrices``). An ``inf`` price
    # does not: ``pct_change`` yields an ``inf`` return on that bar and a NaN
    # on the next one, so the equity curve's cumulative product carries
    # inf/nan while ``_calculate_metrics`` reports the no-evidence tuple --
    # an internally inconsistent result, and under the pinned ``-W error`` a
    # fatal ``RuntimeWarning: invalid value encountered in accumulate`` from
    # ``(1.0 + portfolio_ret).cumprod()``. Map every non-finite price to NaN
    # so an infinite price is handled exactly like a missing one (fail
    # closed), and the whole result stays finite. A finite panel is
    # bit-identical: ``astype(float)`` and the ``isfinite`` mask are no-ops
    # on it.
    prices = prices.astype(float)
    prices = prices.where(np.isfinite(prices) & (prices != 0.0))

    # A column that is entirely NaN has no price data at all. Keeping it would
    # make ``pct_change`` produce all-NaN, ``fillna(0.0)`` turn it to 0.0 returns,
    # and ``signals.reindex`` create a zero-weight position -- a silent data-loss
    # where the runner thinks it is trading the symbol but contributes nothing.
    # Drop such columns from both prices and signals with a warning so the
    # failure is visible. A fully-finite panel is unchanged.
    all_nan_cols = prices.columns[prices.isna().all()].tolist()
    if all_nan_cols:
        logger.warning(
            f"Dropping {len(all_nan_cols)} symbol(s) with no valid price data: {all_nan_cols}"
        )
        prices = prices.drop(columns=all_nan_cols)
        signals = signals.drop(columns=all_nan_cols, errors="ignore")

    # A DatetimeIndex and a non-datetime index cannot be aligned unambiguously:
    # pandas ``reindex`` does not match them and yields an all-NaN frame, which
    # the ``ffill().fillna(0.0)`` below turns into zero exposure -- a silent
    # no-trade rather than an error. A tz-aware index and a tz-naive index, or
    # a DatetimeIndex and a PeriodIndex, likewise carry incompatible time
    # bases: the naive panel carries no offset and there is no correct way to
    # choose one, and guessing would reintroduce a silent wrong answer. Fail
    # closed with a clear message instead. Both-naive and both-tz-aware (pandas
    # aligns instants across zones, so different zones are fine) are untouched,
    # as are two non-datetime indexes of the same kind.
    prices_is_dti = isinstance(prices.index, pd.DatetimeIndex)
    signals_is_dti = isinstance(signals.index, pd.DatetimeIndex)
    if prices_is_dti != signals_is_dti:
        raise ValueError(
            "prices and signals must share a time basis: got a DatetimeIndex on "
            "one side and a non-DatetimeIndex (e.g. RangeIndex or PeriodIndex) "
            "on the other; normalize both to the same index type before calling "
            "run_backtest"
        )
    if prices_is_dti and signals_is_dti:
        prices_aware = prices.index.tz is not None
        signals_aware = signals.index.tz is not None
        if prices_aware != signals_aware:
            raise ValueError(
                "prices and signals must share a time basis: got a "
                f"{'tz-aware' if prices_aware else 'tz-naive'} prices index and a "
                f"{'tz-aware' if signals_aware else 'tz-naive'} signals index; "
                "normalize both to the same awareness (and, when aware, the "
                "same time basis) before calling run_backtest"
            )

    # Align signals to the price panel (common index / columns), forward-fill
    # targets so a position holds until the next explicit target, then fill any
    # remaining NaN (e.g. a brand-new column) with zero exposure.
    index = prices.index
    columns = list(prices.columns)
    sig = signals.reindex(index=index, columns=columns)
    positions = sig.ffill().fillna(0.0).astype(float)

    # Per-symbol price returns; bar 0 has no prior return and is filled with 0.
    asset_ret = prices[columns].astype(float).pct_change().fillna(0.0)

    # Position-size cap, then short-sale clipping.
    # Screened through ``_finite_non_negative_float`` (see the
    # ``initial_capital`` note above): a bare ``float()``/``isfinite``
    # raised on non-real config shapes out of a builder whose contract is
    # the 0.0 no-exposure boundary. Every finite non-negative value is
    # unchanged, so the clean path is bit-identical.
    # A negative or non-finite per-asset cap is a sign error or an impossible
    # bound, not a cap. ``positions.clip(lower=-max_pos, upper=max_pos)`` with a
    # negative ``max_pos`` inverts the two bounds (pandas then applies neither
    # as intended -- measured: ``clip(1.0, -1.0)`` leaves an oversized signal
    # at the negated bound), and with ``nan``/``inf`` it silently disables the
    # cap entirely, so a vol-scaled TSMOM signal of ``3.0`` reaches the book at
    # full size instead of being capped. Normalize to ``0.0`` -- the no-exposure
    # boundary, the same fail-closed choice already made for a negative or
    # non-finite ``max_leverage`` -- so a bad cap can only ever *remove*
    # exposure, never manufacture it. Every finite non-negative value is
    # unchanged, so the clean path is bit-identical.
    max_pos = _finite_non_negative_float(cfg.max_position_size)
    if max_pos is None:
        max_pos = 0.0
    positions = positions.clip(lower=-max_pos, upper=max_pos)
    # ``allow_short`` gets the same screen: a bare ``bool()`` made a quoted
    # ``"false"`` truthy (shorts permitted against the caller's intent) and
    # raised on a non-0-d array. ``_allow_short_flag`` fails closed to
    # ``False`` (no shorts) on every degenerate shape; valid flags are
    # unchanged, so the clean path is bit-identical.
    if not _allow_short_flag(cfg.allow_short):
        positions = positions.clip(lower=0.0)

    # Futures with a degenerate multiplier cannot be traded: fail closed by
    # removing exposure for that symbol.
    if cfg.asset_class == AssetClass.FUTURE:
        cost_model: CostModel = cfg.cost_model
        for sym in columns:
            multiplier = cost_model.get_future_contract_multiplier(sym)
            if not (math.isfinite(multiplier) and multiplier > 0.0):
                positions[sym] = 0.0

    max_leverage = _finite_non_negative_float(cfg.max_leverage)
    if max_leverage is None:
        max_leverage = 0.0

    # Gross-leverage normalization: scale every position down when gross
    # exposure exceeds max_leverage.
    gross = positions.abs().sum(axis=1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        scale = np.where(
            gross > max_leverage,
            max_leverage / gross,
            1.0,
        )
    scale = np.where(np.isfinite(scale) & (gross > 0.0), scale, 1.0)
    positions = positions.multiply(scale, axis=0)

    # Position changes drive trades and costs; the initial exposure is a change
    # from a zero prior position.
    prior = positions.shift(1).fillna(0.0)
    position_change = positions - prior

    # Per-symbol cost rate (fraction of notional weight changed).
    cost_model: CostModel = cfg.cost_model
    asset_class = cfg.asset_class
    rates: pd.Series | None = None
    impact_cost: pd.DataFrame | None = None
    if asset_class == AssetClass.EQUITY:
        base_rate = cost_model.equity_cost_bps() / 10_000.0
        rates = pd.Series(base_rate, index=columns)
        impact_cost = pd.DataFrame(0.0, index=index, columns=columns)
        # The market-impact coefficient is a *charge*: it scales the impact cost
        # the engine SUBTRACTS from the portfolio return (engine.py:550), so a
        # negative coefficient is a sign error that MANUFACTURES P&L --
        # ``position_change.abs() * (negative * participation)`` is a negative
        # cost and ``portfolio_ret = ... - costs`` then ADDS it (measured: a
        # -10 bps/pct coefficient turned a -0.0012 entry-bar return into
        # +0.0010). A non-finite coefficient is the same class: ``inf`` makes
        # the impact cost ``inf`` so the cost sum is ``inf`` and the return
        # ``-inf`` (a non-finite series the metrics then silently void), while
        # ``nan`` is truthy and poisons the cost sum (skipped by ``sum``) so the
        # impact charge is silently dropped. The sibling
        # ``CostModel.equity_cost_bps`` already fails closed on the same operand
        # (returns 0.0), but this separate impact loop read the raw attribute
        # and bypassed that guard. Normalize to ``0.0`` -- the no-impact
        # boundary -- so a bad coefficient can only ever REMOVE the impact
        # charge, never invert or blow it up. Every finite non-negative
        # coefficient is unchanged, so the clean path is bit-identical.
        impact_coef = _finite_non_negative_float(cost_model.equity_impact_bps_per_pct_adv)
        if impact_coef is None:
            impact_coef = 0.0
        if impact_coef and adv is not None:
            for sym in columns:
                adv_sym = _adv_for_symbol(adv, sym)
                if adv_sym is None:
                    continue
                price_sym = prices[sym].astype(float)
                participation = position_change[sym].abs() * capital / (price_sym * adv_sym) * 100.0
                impact_cost[sym] = position_change[sym].abs() * (
                    impact_coef * participation / 10_000.0
                )
    elif asset_class == AssetClass.CRYPTO:
        rate = cost_model.crypto_cost_bps() / 10_000.0
        rates = pd.Series(rate, index=columns)

    costs = pd.DataFrame(0.0, index=index, columns=columns)
    if rates is not None:
        costs = position_change.abs().multiply(rates, axis=1)
        if impact_cost is not None:
            costs = costs + impact_cost
    elif asset_class == AssetClass.FUTURE:
        for sym in columns:
            multiplier = cost_model.get_future_contract_multiplier(sym)
            if not (math.isfinite(multiplier) and multiplier > 0.0):
                continue
            per_contract = cost_model.future_cost_per_contract(sym)
            price_sym = prices[sym].astype(float)
            contracts = position_change[sym].abs() * capital / (price_sym * multiplier)
            costs[sym] = contracts * per_contract / capital
    # Unknown asset class: zero costs (costs stays zero).

    # Bar t earns the position from bar t-1, minus the cost charged at bar t.
    portfolio_ret = (prior * asset_ret).sum(axis=1) - costs.sum(axis=1)
    portfolio_ret = portfolio_ret.fillna(0.0).astype(float)

    equity_curve = (1.0 + portfolio_ret).cumprod() * capital

    # Trade log: one row per nonzero position change.
    trade_rows = []
    change_mask = position_change.abs() > 0
    for sym in columns:
        sym_change = position_change.loc[change_mask[sym], sym]
        if len(sym_change) == 0:
            continue
        for ts, wc in sym_change.items():
            side = "buy" if wc > 0 else "sell"
            price = float(prices.loc[ts, sym])
            cost = float(costs.loc[ts, sym])
            trade_rows.append(
                {
                    "timestamp": ts,
                    "symbol": sym,
                    "side": side,
                    "weight_change": float(wc),
                    "price": price,
                    "cost": cost,
                }
            )
    trades = pd.DataFrame(
        trade_rows,
        columns=["timestamp", "symbol", "side", "weight_change", "price", "cost"],
    )

    backtester = VectorizedBacktester(cfg)
    metrics = backtester._calculate_metrics(portfolio_ret, equity_curve, trades)

    return BacktestResult(
        config=cfg,
        equity_curve=equity_curve,
        returns=portfolio_ret,
        positions=positions,
        trades=trades,
        metrics=metrics,
    )


__all__ = [
    "AssetClass",
    "BacktestConfig",
    "BacktestResult",
    "CostModel",
    "VectorizedBacktester",
    "run_backtest",
]
