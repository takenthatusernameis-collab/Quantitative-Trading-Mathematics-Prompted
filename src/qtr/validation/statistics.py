"""Statistical validation utilities for quantitative trading research."""

import warnings
from itertools import combinations as _combinations
from typing import Any, Optional

import numpy as np
import pandas as pd
from scipy import stats


def bootstrap_confidence_interval(
    data: np.ndarray,
    statistic: callable = np.mean,
    confidence: float = 0.95,
    n_bootstrap: int = 1000,
    random_state: int | None = None,
) -> tuple[float, float]:
    """
    Compute bootstrap confidence interval for a statistic.

    Args:
        data: Input data array
        statistic: Function to compute statistic (default: mean)
        confidence: Confidence level (default: 0.95)
        n_bootstrap: Number of bootstrap samples
        random_state: Random seed for reproducibility

    Returns:
        Tuple of (lower_bound, upper_bound)
    """
    rng = np.random.default_rng(random_state)

    # Reduce to a plain float ndarray once, here. Every statistic below is
    # then a function of the data alone and not of the container the caller
    # happened to pass (a ``pandas.Series`` and a ``numpy.ndarray`` holding
    # the same numbers produce the same interval). The conversion also makes
    # the ``np.isfinite`` screen below well defined for an object array,
    # which would otherwise raise ``TypeError`` inside the ufunc.
    data = np.asarray(data, dtype=float)

    n = len(data)
    if n == 0:
        return (np.nan, np.nan)

    # Non-finite-data guard. The interval is the empirical percentiles of
    # ``n_bootstrap`` resamples, so it is only defined on a set of finite
    # observations:
    #
    # * a non-finite element (the H58/H61/H62 input class -- an `inf`, a
    #   `-inf` or a `nan` reaching a pure function that has no caller to
    #   filter for it) is not a missing value, it is an impossible
    #   observation. The resample draws it into ``bootstrap_stats`` and
    #   ``np.percentile`` then interpolates across it: numpy's quantile
    #   linear interpolation computes ``b - a`` between adjacent order
    #   statistics and raises ``RuntimeWarning: invalid value encountered
    #   in scalar subtract`` whenever one of the pair is non-finite. Under
    #   ``pytest -W error`` that warning becomes an error out of a
    #   function every caller treats as returning a tuple of two floats.
    #   The result is also internally inconsistent -- an `inf` input
    #   returns one finite bound and one `nan` bound (measured:
    #   ``bootstrap([inf, 1, 2])`` -> ``(1.158, nan)``), so a caller reading
    #   the interval sees half an answer and half a void.
    #
    # The fail-closed result is ``(nan, nan)`` -- the same tuple the
    # empty-data path returns, so a caller reading the bounds sees "no
    # evidence" rather than a half-finite interval or an exception. For
    # every finite input the arithmetic is bit-identical to before: the
    # guard only short-circuits the degenerate cases. See
    # tests/test_statistics.py::TestBootstrapConfidenceInterval.
    if not np.all(np.isfinite(data)):
        return (np.nan, np.nan)

    # Degenerate-bootstrap guard. The interval is the empirical percentiles
    # of ``n_bootstrap`` resamples, so it is only defined when there is at
    # least one resample to draw from and the confidence level is a real
    # probability:
    #
    # * ``n_bootstrap <= 0`` produces an empty ``bootstrap_stats`` list and
    #   ``np.percentile([], ...)`` then raises ``IndexError: index -1 is out
    #   of bounds for axis 0 with size 0`` -- a crash out of a function every
    #   caller treats as returning a tuple of two floats. The crash is
    #   reachable from the public API with no caller-side filtering:
    #   ``parameter_sensitivity`` forwards its own ``n_bootstrap`` straight
    #   through here, so a caller that sets it to zero or a negative value
    #   (or that receives 0 through a misconfiguration) hits it.
    # * ``confidence`` outside (0, 1] is not a confidence level. ``confidence
    #   <= 0`` sends both percentile arguments to 0 and returns
    #   ``(median, median)`` -- a zero-width interval at the middle of the
    #   distribution, which claims a precision the resample does not have.
    #   ``confidence < 0`` sends them negative and returns ``(max, min)``,
    #   an INVERTED interval with the bounds swapped, which is silently
    #   wrong rather than loud. ``confidence > 1`` sends both arguments above
    #   100 and ``np.percentile`` raises ``ValueError: Percentiles must be in
    #   the range [0, 100]``. A caller who meant to pass a percentage (50
    #   rather than 0.5) gets a crash or an inverted interval instead of a
    #   clear rejection.
    #
    # The valid domain keeps ``confidence == 1.0`` (both percentiles sit at
    # the extremes and the interval is the full range ``[min, max]``, which
    # is the correct answer at 100% confidence) and rejects everything else
    # degenerate. The fail-closed result is ``(nan, nan)`` -- the same tuple
    # the empty-data path returns, so a caller reading the bounds sees "no
    # evidence" rather than a swapped pair, a zero-width middle, or an
    # exception. For every input in the valid domain the arithmetic is
    # bit-identical to before. See tests/test_statistics.py.
    # The two operands must also be real scalars of the right kind. The
    # comparisons below used to run on the raw operands, so a ``str``/
    # ``None``/list/complex/``Decimal``/``Fraction`` confidence (a quoted
    # YAML level, reachable through ``sharpe_ratio_ci``'s straight
    # forwarding) raised ``TypeError`` instead of failing closed, a
    # ``Decimal`` confidence that passed the comparison crashed later in
    # ``np.percentile``, a bool was silently accepted as ``1``, and a
    # non-integer or bool ``n_bootstrap`` crashed ``range()`` -- while a
    # huge-``int`` ``n_bootstrap`` (``10**400``, from a YAML integer or an
    # env-override ``int()`` parse, both arbitrary-precision) entered an
    # unbounded resample loop. ``confidence`` therefore takes the same
    # screen as ``walk_forward_splits``' ``train_ratio`` and
    # ``n_bootstrap`` the same count screen (an ``int``/``np.integer`` or a
    # 0-d integer array, no larger than ``np.intp`` can index); valid-domain
    # operands are not converted, so their arithmetic is unchanged.
    # ``random_state`` is deliberately not screened here: it is consumed by
    # ``np.random.default_rng`` above, which validates its own seed type.
    def _is_real_scalar(value: object) -> bool:
        if isinstance(value, (bool, np.bool_)):
            return False
        if isinstance(value, np.ndarray):
            if value.shape != () or value.dtype.kind not in "fiu":
                return False
            return bool(np.isfinite(float(value)))
        if isinstance(value, (int, float, np.integer, np.floating)):
            try:
                return bool(np.isfinite(float(value)))
            except (TypeError, OverflowError, ValueError):
                return False
        return False

    def _is_valid_n_bootstrap(value: object) -> bool:
        if isinstance(value, (bool, np.bool_)):
            return False
        if isinstance(value, np.ndarray):
            return (
                value.shape == ()
                and value.dtype.kind in "iu"
                and bool(value <= np.iinfo(np.intp).max)
            )
        if not isinstance(value, (int, np.integer)):
            return False
        return bool(value <= np.iinfo(np.intp).max)

    if (
        not _is_valid_n_bootstrap(n_bootstrap)
        or n_bootstrap <= 0
        or not _is_real_scalar(confidence)
        or not (0.0 < confidence <= 1.0)
    ):
        return (np.nan, np.nan)

    bootstrap_stats = []
    for _ in range(n_bootstrap):
        sample = data[rng.integers(0, n, n)]
        bootstrap_stats.append(statistic(sample))

    alpha = (1 - confidence) / 2
    lower = np.percentile(bootstrap_stats, 100 * alpha)
    upper = np.percentile(bootstrap_stats, 100 * (1 - alpha))
    return (lower, upper)


def sharpe_ratio(
    returns: np.ndarray,
    risk_free: float = 0.0,
    periods_per_year: int = 252,
) -> float:
    """Compute annualized Sharpe ratio.

    The annualization factor ``periods_per_year`` must be finite and strictly
    positive: it multiplies the ratio by ``sqrt(periods_per_year)`` and
    divides the risk-free rate by itself. A zero period count divided the
    risk-free term by zero and raised ``ZeroDivisionError``; a negative one
    multiplied by the square root of a negative number and emitted ``nan``;
    a ``nan``/``inf`` period count likewise poisoned the result. All are
    config-degenerate inputs a caller has no way to filter on its own (the
    default is a bare int), so they fail closed to ``0.0`` -- the no-evidence
    result the module already uses for an empty series and a zero-variance
    series.

    The annual risk-free rate ``risk_free`` is the other scalar operand and is
    guarded the same way. It is subtracted from the mean return, so a
    non-finite value (an ``inf``/``-inf``/``nan`` reaching a pure function that
    has no caller to filter for it) makes ``excess`` non-finite and the ratio
    ``nan``/``-inf`` -- a non-finite result that silently voids every gate
    reading it, and the same input class the ``periods_per_year`` guard above
    closes. It fails closed to ``0.0`` like every other degenerate scalar; for
    every finite ``risk_free`` the arithmetic is bit-identical.

    Neither scalar may be a non-real or non-scalar stand-in (a ``str``,
    ``None``, a list, a complex, a ``Decimal``/``Fraction``, a ``bool``, or a
    huge ``int`` ``np.isfinite`` cannot screen): those raised or silently
    coerced (a complex ``risk_free`` returned a complex Sharpe) instead of
    failing closed to ``0.0``, mirroring ``benchmark_significance_gate``.
    """
    returns = np.asarray(returns, dtype=float)
    if returns.size == 0:
        return 0.0

    # Non-real-scalar guard on both scalar operands, mirroring
    # ``benchmark_significance_gate``. The ``np.isfinite`` screens below
    # used to walk straight into a non-real operand: a ``str``/``None``/
    # list/complex/``Decimal``/``Fraction`` count or rate raised
    # ``TypeError`` out of a function every caller treats as returning a
    # float, a huge ``int`` (``10**400``) raised the same way inside
    # ``np.isfinite``, and a complex ``risk_free`` silently returned a
    # complex Sharpe. ``bool`` was accepted as ``1``/``0`` in both
    # positions, as the sibling guards here reject it. Both operands
    # fail closed to ``0.0`` -- the no-evidence result above. The valid
    # domain (``int``/``float``/numpy real scalars and 0-d numeric
    # ndarrays, the shapes ``np.isfinite`` has always accepted here)
    # keeps its arithmetic bit-identical: the operands are not converted.
    def _is_real_scalar(value: object) -> bool:
        if isinstance(value, (bool, np.bool_)):
            return False
        if isinstance(value, (int, float, np.integer, np.floating)):
            return True
        return isinstance(value, np.ndarray) and value.ndim == 0 and value.dtype.kind in "fiu"

    if not (_is_real_scalar(periods_per_year) and _is_real_scalar(risk_free)):
        return 0.0
    try:
        periods_finite = bool(np.isfinite(periods_per_year))
        risk_free_finite = bool(np.isfinite(risk_free))
    except (TypeError, OverflowError):
        return 0.0
    if not periods_finite or periods_per_year <= 0:
        return 0.0
    if not risk_free_finite:
        return 0.0
    excess = returns - risk_free / periods_per_year
    # Tolerance guard: a constant return series has std ~1e-19 from float
    # noise, not exactly 0.0, so an exact `== 0` check misses it and
    # divides by a near-zero value, producing a garbage huge Sharpe.
    #
    # The guard is `np.isfinite(std) and std > 1e-15`, not `std <= 1e-15`:
    # a non-finite standard deviation (the series carries an `inf`, a `-inf`
    # or a `nan` -- the H58/H61 input class, reachable whenever a runner builds
    # a return series from `prices.pct_change()` and a price crosses zero or a
    # roll gap is unbounded) makes ``std <= 1e-15`` evaluate to ``False``
    # (NaN compares unordered), so the old guard did NOT fire and the function
    # proceeded to divide `excess.mean()` (inf or nan) by a nan std, emitting
    # ``nan``. The engine's own Sharpe guard
    # (``engine.py:414`` ``returns.std(ddof=0) > 1e-15``) fires on the same
    # input and reports ``0.0``, so the two implementations disagreed on an
    # input the record actually contains -- the failure the cross-module
    # agreement contract (tests/test_engine_metric_agreement.py) exists to
    # catch. Both now report 0.0 for every non-finite input. For every finite
    # input the arithmetic is bit-identical to before.
    #
    # Computing the std on a non-finite series raises
    # ``RuntimeWarning: invalid value encountered in subtract`` (numpy's
    # reduction of an inf/nan) and, under ``pytest -W error``, that warning
    # becomes an error before the guard can fire. The warning is noise: the
    # input is deliberately non-finite and the guard's whole job is to short
    # circuit it, so it is swallowed here and the *result* is what is
    # measured. See
    # tests/test_statistics.py::TestSharpeRatio::test_the_contract_rejects_the_pre_fix_non_finite_guard.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        with np.errstate(invalid="ignore", divide="ignore"):
            std = float(returns.std())
    if not np.isfinite(std) or std <= 1e-15:
        return 0.0
    return excess.mean() / std * np.sqrt(periods_per_year)


def bars_per_year(index: pd.DatetimeIndex) -> float:
    """
    Empirical number of bars per calendar year implied by a bar index.

    The annualization multiplier of a Sharpe ratio (and of any other
    mean/volatility statistic) is only meaningful if it matches the bar
    frequency of the series being summarized. This helper derives that
    multiplier from the timestamps themselves, so an hourly series is scaled
    by its own bar count per year rather than by a hard-coded daily constant.

    Args:
        index: Bar timestamps (DatetimeIndex, or anything convertible to one)

    Returns:
        Bars per calendar year. NaN when the index has fewer than two bars,
        spans no measurable time, or is not a timestamp axis (a numeric /
        positional index such as a ``RangeIndex``, or any other
        non-datetime-convertible axis such as a categorical/object string
        index, a ``MultiIndex``, a ``PeriodIndex``, a ``TimedeltaIndex`` or an
        ``IntervalIndex``).
    """
    if isinstance(index, pd.DatetimeIndex):
        idx = index
    else:
        # A numeric index is a *positional* axis, not a timestamp axis.
        # ``pd.DatetimeIndex`` coerces it by interpreting the integers as
        # nanoseconds since the Unix epoch, so a ``RangeIndex(3)`` becomes
        # 1970-01-01T00:00:00.000000001 .. .000000003 and the span is two
        # nanoseconds -- a bars-per-year of ~4.7e16. That garbage factor then
        # scales ``annualized_sharpe`` by ``sqrt(4.7e16)`` ~= 2.2e8 (measured:
        # 1.76e8 for three returns whose daily-annualized Sharpe is 18.99), a
        # silent nine-orders-of-magnitude corruption rather than an error. A
        # ``RangeIndex`` is the *default* index of ``pd.Series(list)`` and of
        # ``frame.reset_index(drop=True)``, so this is reachable from the public
        # API with no caller-side filtering. Refuse it (NaN -> the no-evidence
        # result, which ``annualized_sharpe`` maps to 0.0) rather than coerce
        # it: this is the same "refuse a non-datetime index rather than
        # manufacture 1970 timestamps" contract as
        # ``DataFetcher._standardize_cached_index`` (fetcher.py:237). A
        # datetime-like non-DatetimeIndex (a list of date strings or
        # ``datetime``/``date`` objects) still converts.
        raw = pd.Index(index)
        if pd.api.types.is_numeric_dtype(raw):
            return float("nan")
        try:
            idx = pd.DatetimeIndex(raw)
        except (TypeError, ValueError):
            # A non-numeric index that is not datetime-convertible is "not a
            # timestamp axis" exactly like the numeric case above, and the
            # docstring's return contract is NaN for that case. A categorical
            # or object string index, a ``MultiIndex``, a ``PeriodIndex``, a
            # ``TimedeltaIndex`` or an ``IntervalIndex`` all reach
            # ``pd.DatetimeIndex`` and raise ``TypeError`` (or a
            # ``DateParseError``, a ``ValueError``) out of a function every
            # caller treats as returning a float; ``annualized_sharpe`` calls
            # this helper directly, so the crash propagated there too. Refuse
            # the axis rather than crash. A datetime-like index (date strings,
            # ``date``/``datetime`` objects, ``Timestamp``s) converts unchanged,
            # so the valid path is bit-identical. See
            # tests/test_statistics.py::TestBarsPerYearNonTimestampIndex.
            return float("nan")
    if len(idx) < 2:
        return float("nan")
    # The span is order-invariant: storage order is not chronological for a
    # descending/shuffled axis, so last-minus-first gave a negative span
    # (descending -> NaN -> annualized_sharpe 0.0) or a truncated span
    # (shuffled endpoints). max-min is the span of the same bars; for an
    # ascending index it is bit-identical to last-minus-first.
    span_days = (idx.max() - idx.min()).total_seconds() / 86400.0
    if span_days <= 0:
        return float("nan")
    return float(len(idx) / (span_days / 365.25))


def annualized_sharpe(
    returns: np.ndarray | pd.Series,
    index: pd.DatetimeIndex,
    risk_free: float = 0.0,
) -> float:
    """
    Sharpe ratio annualized by the bar frequency of ``index``.

    Unlike :func:`sharpe_ratio` with its default ``periods_per_year=252``,
    the multiplier is derived from the bar timestamps, so an hourly series
    is scaled by ``sqrt(bars_per_year)`` (its own frequency) and a daily
    series by ``sqrt(252)``.

    Args:
        returns: Per-bar return series
        index: Bar timestamps for ``returns`` (same length, aligned)
        risk_free: Annual risk-free rate

    Returns:
        Annualized Sharpe ratio (0.0 when the frequency cannot be inferred).
    """
    bpy = bars_per_year(index)
    if not np.isfinite(bpy) or bpy <= 0:
        return 0.0
    return sharpe_ratio(np.asarray(returns, dtype=float), risk_free=risk_free, periods_per_year=bpy)


def sharpe_ratio_ci(
    returns: np.ndarray,
    risk_free: float = 0.0,
    periods_per_year: int = 252,
    confidence: float = 0.95,
    n_bootstrap: int = 1000,
    random_state: int | None = None,
) -> tuple[float, float]:
    """Bootstrap confidence interval for Sharpe ratio."""

    def sharpe_func(x):
        return sharpe_ratio(x, risk_free, periods_per_year)

    return bootstrap_confidence_interval(
        returns, sharpe_func, confidence, n_bootstrap, random_state
    )


def walk_forward_splits(
    n_samples: int,
    n_splits: int = 5,
    train_ratio: float = 0.7,
    gap: int = 0,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """
    Generate walk-forward train/test splits.

    Args:
        n_samples: Total number of samples
        n_splits: Number of walk-forward windows
        train_ratio: Fraction of each window for training
        gap: Gap between train and test (to prevent leakage)

    Returns:
        List of (train_indices, test_indices) tuples
    """

    # Degenerate-input guard. A walk-forward split is only defined on a
    # finite, non-negative sample count, a finite split count, a finite
    # train ratio and a finite, non-negative gap. The function used to walk
    # straight into the arithmetic on config-degenerate scalars:
    #
    # * a non-finite ``train_ratio`` (nan/inf/-inf) makes ``int(len * r)``
    #   raise ``ValueError: cannot convert float NaN/infinity to integer``;
    # * a non-finite ``gap`` makes ``np.arange(split_point + gap, end)``
    #   raise ``ValueError: arange: cannot compute length``;
    # * a non-finite ``n_samples`` makes the window/end arithmetic raise or
    #   produce a bogus split.
    #
    # All are bare scalar parameters a caller has no way to filter on its
    # own, so they fail closed to ``[]`` -- the no-evidence result the
    # function already returns for an empty/degenerate window -- rather than
    # raising. For every finite input the arithmetic is bit-identical to
    # before.
    def _wf_finite(v: object) -> bool:
        try:
            return bool(np.isfinite(v))
        except (TypeError, OverflowError, ValueError):
            return False

    def _wf_real_scalar(v: object) -> bool:
        # train_ratio must be a real scalar fraction: reject bool, complex,
        # str, None, list, non-0-d arrays and huge ints that would otherwise
        # crash np.isfinite / int(len * train_ratio) (caller-shaped via
        # YAML/env). A 0-d numeric ndarray is a shape the arithmetic has
        # always accepted here, so it stays valid when finite.
        if isinstance(v, (bool, np.bool_)):
            return False
        if isinstance(v, np.ndarray):
            if v.shape != () or v.dtype.kind not in "fiu":
                return False
            return bool(np.isfinite(float(v)))
        if isinstance(v, (int, float, np.integer, np.floating)):
            try:
                return bool(np.isfinite(float(v)))
            except (TypeError, OverflowError, ValueError):
                return False
        return False

    if not all(_wf_finite(v) for v in (n_samples, n_splits, gap)):
        return []
    if not all(
        isinstance(v, (int, np.integer)) and not isinstance(v, bool)
        for v in (n_samples, n_splits, gap)
    ):
        return []
    if not _wf_real_scalar(train_ratio):
        return []
    # train_ratio is a fraction of the window. Finite values outside
    # [0, 1] already yielded no splits (an empty train or test side), and
    # a huge finite ratio made np.arange try to allocate a window-sized
    # multiple of the data (MemoryError first-hand at 1e9); fail closed
    # to the same [] instead. Comparisons run on the original operand
    # (already screened as a finite real scalar), so in-range values keep
    # their original type in the arithmetic below and are bit-identical.
    if train_ratio < 0 or train_ratio > 1:
        return []
    if n_samples < 0 or gap < 0 or n_splits <= 0:
        return []
    window_size = n_samples // n_splits
    if window_size == 0:
        return []
    splits = []

    for i in range(n_splits):
        start = i * window_size
        # Last window absorbs any trailing samples dropped by integer division,
        # so the full series is covered instead of silently ignoring the tail.
        end = n_samples if i == n_splits - 1 else (i + 1) * window_size
        window_indices = np.arange(start, end)

        split_point = start + int(len(window_indices) * train_ratio)
        train_idx = np.arange(start, split_point)
        test_idx = np.arange(split_point + gap, end)

        if len(train_idx) > 0 and len(test_idx) > 0:
            splits.append((train_idx, test_idx))

    return splits


def multiple_testing_correction(
    p_values: np.ndarray,
    method: str = "bonferroni",
    alpha: float = 0.05,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Apply multiple testing correction.

    Args:
        p_values: Array of p-values
        method: "bonferroni" or "benjamini_hochberg" (FDR)
        alpha: Significance level

    Returns:
        Tuple of (rejected, adjusted_p_values)
    """
    try:
        p_values = np.asarray(p_values, dtype=float)
        n = len(p_values)
    except (TypeError, ValueError):
        return np.zeros(0, dtype=bool), np.ones(0, dtype=float)

    # Degenerate-input guard. A multiple-testing correction is only defined
    # on a set of valid p-values, and every adjusted p-value in BOTH
    # branches depends on ``n`` (bonferroni: ``p * n``; BH: ``p * n /
    # (i + 1)``), so a single bad element corrupts the whole set rather than
    # staying isolated. The function used to walk straight into the
    # arithmetic on:
    #
    # * a non-finite p-value (the H58/H61/H62 input class -- an `inf`, a
    #   `-inf` or a `nan` reaching a pure function that has no caller to
    #   filter for it). A `nan` propagates through ``p * n`` and
    #   ``min(nan, 1.0)`` unchanged, so the adjusted p-value for that one
    #   test is `nan` while every OTHER test in the same set gets a finite
    #   value -- an internally inconsistent result that silently voids one
    #   test's adjustment while certifying the rest.
    # * a negative p-value or one above 1.0, which are not p-values at all.
    #   ``min(p * n, 1.0)`` caps an above-1 p-value at 1.0 (harmless: it is
    #   not rejected), but a NEGATIVE p-value caps to itself and then
    #   ``adjusted < alpha`` is True for any alpha > 0, so the correction
    #   REJECTS a hypothesis whose input was not even a valid significance
    #   level -- a false positive manufactured out of a bad input. The BH
    #   branch rejects the same negative input by the same mechanism (its
    #   monotonicity pass propagates the negative value upward).
    #
    # The fail-closed result is the no-evidence tuple: every test left
    # unadjusted (adjusted p-value 1.0, the maximally non-significant
    # value) and nothing rejected. A caller gating on ``rejected`` fails
    # closed, and a caller reading ``adjusted`` sees 1.0 rather than a `nan`
    # or a `-inf``. For every input in the valid domain the arithmetic is
    #   bit-identical to before: this block only short-circuits the
    #   degenerate cases. See tests/test_statistics.py.
    if n > 0 and (
        np.any(~np.isfinite(p_values)) or np.any(p_values < 0.0) or np.any(p_values > 1.0)
    ):
        return np.zeros(n, dtype=bool), np.ones(n, dtype=float)

    # Scalar-operand guard on ``alpha``. The significance level is the
    # threshold the adjusted p-values are compared against in BOTH branches
    # (``adjusted < alpha``), so a degenerate ``alpha`` does not just corrupt
    # one test -- it inverts the decision for the entire set:
    #
    # * a non-finite ``alpha`` (the H58/H61/H62 input class -- an ``inf``, a
    #   ``-inf`` or a ``nan`` reaching a pure function that has no caller to
    #   filter for it) is not a significance level. ``adjusted < inf`` is
    #   True for every finite adjusted p-value, so an ``inf`` alpha
    #   manufactures a REJECTION for every test -- a fabricated all-reject.
    #   ``adjusted < nan`` is False (unordered), so a ``nan`` alpha rejects
    #   nothing; ``adjusted < -inf`` is also False. Both manufacture an
    #   all-accept.
    # * ``alpha <= 0`` is not a significance level. ``adjusted < 0`` is
    #   False for every adjusted p-value in [0, 1], so the correction
    #   rejects nothing -- harmless in itself, but it is the degenerate
    #   boundary.
    # * ``alpha >= 1`` is not a valid significance level either. At
    #   ``alpha == 1`` the comparison is ``adjusted < 1``, which accepts any
    #   test with adjusted < 1.0 (i.e. every test that was not already
    #   capped at 1.0), so the significance floor drops out. For ``alpha > 1``
    #   the comparison is True for ALL finite adjusted p-values, so the
    #   correction rejects everything -- a vacuous gate that certifies noise.
    #
    # The valid domain keeps ``alpha`` strictly inside (0, 1): a probability
    # that is neither zero nor certainty. The fail-closed result is the
    # same no-evidence tuple as the degenerate p-values path: every test
    # left unadjusted (adjusted p-value 1.0) and nothing rejected. A caller
    # gating on ``rejected`` fails closed, and a caller reading ``adjusted``
    # sees 1.0 rather than a manufactured decision. For every finite
    # ``alpha`` in (0, 1) the arithmetic is bit-identical to before.
    #
    # A non-real / non-scalar ``alpha`` fails closed the same way. The
    # screen below used to call ``np.isfinite(alpha)`` and the range
    # comparison directly, so a ``str`` (a quoted YAML significance level),
    # ``None``, a list, a complex, a ``Decimal``/``Fraction`` or a huge
    # ``int`` (``10**400``, reachable from a YAML integer or an
    # env-override ``int()`` parse) raised ``TypeError``/``ValueError``
    # out of a gate whose contract is to fail closed on degenerate
    # inputs -- the same operand class ``benchmark_significance_gate``
    # and ``validate_strategy`` already screen with a guarded
    # evaluation. The condition is evaluated unchanged inside the guard,
    # so every operand the expression has always accepted (real scalars,
    # 0-d and 1-element numeric arrays) keeps its arithmetic
    # bit-identical; only operands that raised now reach the
    # no-evidence tuple.
    def _alpha_in_domain(value: object) -> bool:
        try:
            return bool(np.isfinite(value) and 0.0 < value < 1.0)
        except (TypeError, OverflowError, ValueError):
            return False

    if not _alpha_in_domain(alpha):
        return np.zeros(n, dtype=bool), np.ones(n, dtype=float)

    if method == "bonferroni":
        adjusted = np.minimum(p_values * n, 1.0)
        rejected = adjusted < alpha
    elif method == "benjamini_hochberg":
        sorted_idx = np.argsort(p_values)
        sorted_p = p_values[sorted_idx]
        adjusted = np.zeros_like(p_values)
        for i, idx in enumerate(sorted_idx):
            adjusted[idx] = min(sorted_p[i] * n / (i + 1), 1.0)
        # Ensure monotonicity
        for i in range(n - 2, -1, -1):
            adjusted[sorted_idx[i]] = min(adjusted[sorted_idx[i]], adjusted[sorted_idx[i + 1]])
        rejected = adjusted < alpha
    else:
        raise ValueError(f"Unknown method: {method}")

    return rejected, adjusted


def _bootstrap_seeds(random_state: int | None, n_streams: int) -> list[int | None]:
    """The per-parameter seeds handed to :func:`bootstrap_confidence_interval`.

    ``None`` is passed through unchanged: it is the *unseeded* marker, so the
    default behaviour of the package is untouched and the bootstrap draws from
    OS entropy. An integer seed is expanded into ``n_streams`` independent
    child seeds, so each parameter row is resampled with its own pattern
    instead of every row sharing one. A row's seed does not depend on how
    many rows are analysed, so extending the grid does not perturb the rows
    already analysed.

    Args:
        random_state: The caller's seed, or ``None`` for the unseeded path
        n_streams: How many independent streams are needed

    Returns:
        One seed per stream (``None`` for the unseeded path)
    """
    if random_state is None:
        return [None] * n_streams
    children = np.random.SeedSequence(random_state).spawn(n_streams)
    return [int(child.generate_state(1, dtype=np.uint32)[0]) for child in children]


def parameter_sensitivity(
    returns: np.ndarray,
    param_values: np.ndarray,
    metric_func: callable = sharpe_ratio,
    n_bootstrap: int = 500,
    random_state: int | None = None,
) -> dict[str, Any]:
    """
    Analyze parameter sensitivity using bootstrap.

    Args:
        returns: Returns for each parameter setting (2D: n_params x n_obs)
        param_values: Parameter values tested
        metric_func: Metric function to evaluate
        n_bootstrap: Bootstrap samples per parameter
        random_state: Random seed for the bootstrap. Pass an integer to make
            the confidence bounds exactly reproducible. The default ``None``
            leaves the bootstrap **unseeded**: the bounds are then drawn from
            OS entropy and differ from call to call (the point estimates --
            ``metrics``, ``optimal_param``, ``stability_ratio``,
            ``metric_std`` -- are deterministic either way).

    Returns:
        Dictionary with sensitivity metrics
    """
    n_params = len(param_values)
    metrics = np.zeros(n_params)
    ci_lower = np.zeros(n_params)
    ci_upper = np.zeros(n_params)

    # Reduce ``returns`` to a plain float ndarray once, here, so the shape
    # guard below is well defined for any array-like the caller passes (a list
    # of lists, a pandas frame) and the per-row loop indexes a real array.
    returns = np.asarray(returns, dtype=float)

    # Degenerate-input guard. The result is a per-parameter dictionary, so it
    # is only defined when there is at least one parameter row to summarize:
    #
    # * an empty ``param_values`` (zero rows, or a length-mismatched ``returns``
    #   that leaves ``n_params == 0``) walks straight into ``np.argmax([])``
    #   and raises ``ValueError: attempt to get argmax of an empty sequence``
    #   -- a crash out of a pure function every caller treats as returning a
    #   dict. The crash is reachable from the public API with no
    #   caller-side filtering: ``validate_strategy`` derives its published
    #   ``param_stability`` from this function's ``optimal_param`` (see
    #   tests/test_parameter_sensitivity_reproducibility.py), so a strategy
    #   with no parameter grid hands an empty array here.
    # * a non-positive ``n_bootstrap`` is forwarded to
    #   ``bootstrap_confidence_interval``, which now fails closed (see its
    #   own guard) -- but only if this function reaches the loop, so the
    #   empty-params crash above would mask it. Both degenerate classes are
    #   caught here, at the top, in one place. The count must also be a real
    #   integer scalar: the bare ``n_bootstrap <= 0`` comparison below raised
    #   ``TypeError`` on a ``str``/``None``/list/complex count (a quoted YAML
    #   integer forwarded straight through) before the fixed bootstrap could
    #   ever see it, and a float/``Decimal``/``Fraction``/bool/1-element-array
    #   or huge-``int`` count (``10**400``, beyond ``np.intp``) slipped past
    #   the comparison and yielded per-row NaN CI bounds with the rest of the
    #   dict silently computed -- instead of this function's own empty-grid
    #   fail-closed dict. The screen mirrors
    #   ``bootstrap_confidence_interval``'s count screen exactly (an
    #   ``int``/``np.integer`` or a 0-d integer array, no larger than
    #   ``np.intp`` can index; bools rejected), so a count this function
    #   accepts is exactly one the bootstrap accepts, and valid-domain
    #   counts are unconverted and bit-identical. ``random_state`` is
    #   deliberately not screened here either: it is consumed by
    #   ``np.random.SeedSequence`` in ``_bootstrap_seeds`` below, which
    #   validates its own seed type (and legitimately accepts shapes such
    #   as a list of ints that a scalar screen would wrongly reject).
    # * a ``returns`` that is not 2-D violates the documented contract
    #   ("2D: n_params x n_obs"). A 1-D array has ``shape[0]`` equal to its
    #   length, so a long 1-D series slips past ``shape[0] < n_params`` and
    #   the loop then scores a SCALAR per row: ``bootstrap_confidence_interval``
    #   reduces that scalar to a 0-D array and ``len()`` of it raises
    #   ``TypeError: len() of unsized object`` out of a function every caller
    #   treats as returning a dict. A 0-D input fails even earlier, on
    #   ``shape[0]``. A 3-D input would score 2-D slices and emit per-row
    #   metrics of the wrong shape. All are the same malformed-shape class the
    #   shape guard below closes.
    #
    # The fail-closed result is the empty-grid tuple: no parameters, no
    # metrics, no optimal parameter, a zero stability ratio and a zero metric
    # standard deviation. A caller gating on ``optimal_param`` or
    #   ``stability_ratio`` fails closed, and a caller iterating the rows
    #   sees an empty set rather than an exception. For every input in the
    #   valid domain the arithmetic is bit-identical to before. See
    #   tests/test_statistics.py.
    def _is_valid_n_bootstrap(value: object) -> bool:
        if isinstance(value, (bool, np.bool_)):
            return False
        if isinstance(value, np.ndarray):
            return (
                value.shape == ()
                and value.dtype.kind in "iu"
                and bool(value <= np.iinfo(np.intp).max)
            )
        if not isinstance(value, (int, np.integer)):
            return False
        return bool(value <= np.iinfo(np.intp).max)

    if (
        n_params == 0
        or returns.ndim != 2
        or returns.shape[0] < n_params
        or not _is_valid_n_bootstrap(n_bootstrap)
        or n_bootstrap <= 0
    ):
        return {
            "param_values": np.asarray(param_values, dtype=float),
            "metrics": np.array([], dtype=float),
            "ci_lower": np.array([], dtype=float),
            "ci_upper": np.array([], dtype=float),
            "optimal_param": np.nan,
            "optimal_metric": 0.0,
            "stability_ratio": 0.0,
            "metric_std": 0.0,
        }

    seeds = _bootstrap_seeds(random_state, n_params)

    for i in range(n_params):
        metrics[i] = metric_func(returns[i])
        ci_lower[i], ci_upper[i] = bootstrap_confidence_interval(
            returns[i], metric_func, n_bootstrap=n_bootstrap, random_state=seeds[i]
        )

    # Find optimal parameter
    opt_idx = np.argmax(metrics)
    opt_param = param_values[opt_idx]
    opt_metric = metrics[opt_idx]

    # Stability: fraction of params within 1 std of optimum
    metric_std = metrics.std()
    stable = np.sum(metrics >= opt_metric - metric_std) / n_params

    return {
        "param_values": param_values,
        "metrics": metrics,
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
        "optimal_param": opt_param,
        "optimal_metric": opt_metric,
        "stability_ratio": stable,
        "metric_std": metric_std,
    }


def regime_analysis(
    returns: np.ndarray,
    regime_labels: np.ndarray,
    metric_func: callable = sharpe_ratio,
) -> dict[str, float]:
    """
    Compute metrics per regime.

    Args:
        returns: Return series
        regime_labels: Regime label for each period
        metric_func: Metric function

    Returns:
        Dictionary with per-regime metrics
    """
    # Degenerate-input guard. The result is a per-regime dictionary, so it is
    # only defined when there is at least one finite return to summarise:
    #
    # * an empty ``returns`` (or a length-mismatched ``regime_labels`` that
    #   leaves nothing to mask) walks straight into ``returns[mask]`` over an
    #   empty array and yields no regimes at all -- harmless in itself, but
    #   the fail-closed result is the empty dict, the same one the
    #   single-observation regime path returns (``len(regime_returns) < 2``),
    #   so the two boundaries agree;
    # * a non-finite return (the H58/H61/H62 input class -- an `inf`, a
    #   `-inf` or a `nan` reaching a pure function that has no caller to
    #   filter for it) is not a missing value, it is an impossible return.
    #   ``regime_returns.mean()`` / ``.std()`` propagate it and, under
    #   ``pytest -W error``, numpy raises ``RuntimeWarning: invalid value
    #   encountered in subtract`` out of a function every caller treats as
    #   returning a dict -- the same silent-void failure the guards in
    #   ``sharpe_ratio`` (§H62), ``compare_to_benchmark`` (§H61/§H79) and
    #   ``stressed_cost_test`` (§H60) already close for the same input class.
    #   The fail-closed result is the empty dict: no regime, no metric, no
    #   evidence. A caller iterating the keys sees nothing rather than a
    #   per-regime statistic computed from an impossible return. For every
    #   finite input the arithmetic is bit-identical to before. See
    #   tests/test_statistics.py::TestRegimeAnalysis.
    returns = np.asarray(returns, dtype=float)
    labels = np.asarray(regime_labels)
    if returns.size == 0 or not np.all(np.isfinite(returns)):
        return {}

    # Shape-alignment guard. A per-regime statistic pairs every return with the
    # label at the same position, so the function is only defined when the two
    # are 1-D and the same length:
    #
    # * a length mismatch (``len(labels) != len(returns)``) walks into
    #   ``returns[labels == regime]`` and numpy raises ``IndexError: boolean
    #   index did not match indexed array`` -- a crash out of a pure function
    #   every caller treats as returning a dict, reachable from the public API
    #   with no caller-side filtering (a runner that drops NaN rows from one
    #   side but not the other, or slices them independently, hands exactly
    #   this pair in);
    # * a non-1-D ``returns`` (a 2-D panel, or a scalar) makes the boolean-mask
    #   indexing raise or silently select rows rather than observations, so a
    #   per-regime mean is not what is being computed;
    # * a non-1-D ``labels`` (a scalar) compares to a scalar, not element-wise,
    #   and ``np.unique`` of a 0-D array is not a per-observation label set.
    #
    # The fail-closed result is the empty dict -- the same one the empty and
    # non-finite paths return, and the same one a regime with fewer than two
    # observations yields. A caller iterating the keys sees no regime rather
    # than a crash or a statistic computed from misaligned observations. For
    # every aligned 1-D input the arithmetic is bit-identical to before. See
    # tests/test_statistics.py::TestRegimeAnalysis.
    if returns.ndim != 1 or labels.ndim != 1 or returns.shape[0] != labels.shape[0]:
        return {}

    unique_regimes = np.unique(labels)
    results = {}

    for regime in unique_regimes:
        mask = labels == regime
        regime_returns = returns[mask]
        if len(regime_returns) > 1:
            results[f"regime_{regime}_sharpe"] = metric_func(regime_returns)
            results[f"regime_{regime}_count"] = len(regime_returns)
            results[f"regime_{regime}_mean"] = regime_returns.mean()
            results[f"regime_{regime}_std"] = regime_returns.std()

    return results


def _fail_closed_annualized_mean(returns: np.ndarray) -> float:
    """Mean of ``returns`` annualised by 252, fail-closed to ``0.0``.

    Degenerate input (an empty series or one carrying `inf`, `-inf` or
    `nan`) yields ``0.0`` with no warning and no exception. Mirrors the
    fail-closed contract of :func:`sharpe_ratio`.
    """
    returns = np.asarray(returns, dtype=float)
    if returns.size == 0:
        return 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = float(returns.mean())
    if not np.isfinite(mean):
        return 0.0
    return mean * 252


def stressed_cost_test(
    base_returns: np.ndarray,
    base_costs: np.ndarray,
    stress_multipliers: dict[str, float] | None = None,
) -> dict[str, float]:
    """
    Test strategy robustness under stressed cost assumptions.

    Args:
        base_returns: Gross returns before costs
        base_costs: Base transaction costs
        stress_multipliers: Dict with keys 'commission', 'spread', 'slippage', 'impact'

    Returns:
        Dictionary with stressed metrics
    """
    # Screen the container itself, not just its entries (Cycles 621/623):
    # the multiplier screen below iterates ``.values()`` and both fail-closed
    # tuples key by iterating the container, so a non-dict container (a YAML
    # ``stress_multipliers:`` string/list/scalar forwarded through caller
    # config -- the same assembly path whose huge-int entries Cycle 612
    # screens) raised ``AttributeError`` on finite inputs and silently keyed
    # the no-evidence tuple by characters/elements on non-finite ones. A
    # non-dict degrades to the ``None`` default dict below; a real dict is
    # used unchanged, so valid calls are bit-identical.
    if not isinstance(stress_multipliers, dict):
        stress_multipliers = {
            "commission": 2.0,
            "spread": 2.0,
            "slippage": 2.0,
            "impact": 5.0,
        }

    # Reduce both inputs to plain float ndarrays once, here. Every arithmetic
    # below is then a function of the data alone and not of the container the
    # caller happened to pass (a ``pandas.Series`` and a ``numpy.ndarray``
    # holding the same numbers produce the same stressed metrics). The
    # conversion also makes the ``np.isfinite`` screen below well defined for
    # an object array, which would otherwise raise ``TypeError`` inside the
    # ufunc.
    base_returns = np.asarray(base_returns, dtype=float)
    base_costs = np.asarray(base_costs, dtype=float)

    # Non-finite-input guard. A stress test is only defined on a set of finite
    # gross returns and finite costs:
    #
    # * a non-finite element in EITHER input (the H58/H61/H62 input class --
    #   an `inf`, a `-inf` or a `nan` reaching a pure function that has no
    #   caller to filter for it) is not a missing value, it is an impossible
    #   return or cost. The arithmetic below walks it straight into
    #   ``base_returns - base_costs * mult`` and numpy raises
    #   ``RuntimeWarning: invalid value encountered in subtract`` out of every
    #   stressor's stressed-returns series. Under ``pytest -W error`` that
    #   warning becomes an error out of a function every caller treats as
    #   returning a dict. The result was also internally inconsistent by
    #   accident rather than by contract: ``_fail_closed_annualized_mean``
    #   already fails closed to 0.0 on a non-finite series, so each entry
    #   reported a 0.0 Sharpe alongside a 0.0 return -- the no-evidence tuple
    #   -- but only because the return helper swallowed the warning the
    #   subtraction emitted in the first place.
    #
    # The fail-closed result is the no-evidence tuple: every stressor's Sharpe
    # and return are 0.0, and the combined stressor's are 0.0 too, so a caller
    # gating on any of them fails closed. For every finite input the
    # arithmetic is bit-identical to before: the guard only short-circuits the
    # degenerate cases. See tests/test_statistics.py::TestStressedCostTest.
    if (base_returns.size > 0 and not np.all(np.isfinite(base_returns))) or (
        base_costs.size > 0 and not np.all(np.isfinite(base_costs))
    ):
        return (
            {f"stressed_{k}_sharpe": 0.0 for k in stress_multipliers}
            | {f"stressed_{k}_return": 0.0 for k in stress_multipliers}
            | {"stressed_combined_sharpe": 0.0, "stressed_combined_return": 0.0}
        )

    # Scalar-operand guard on the stress multipliers. A stress test is only
    # defined when every multiplier is a finite, non-negative real number:
    # ``stressed_costs = base_costs * mult`` and ``stressed_returns =
    # base_returns - stressed_costs``, so a NEGATIVE multiplier is a sign error
    # that subtracts a negative cost -- it ADDS to the return and manufactures
    # P&L, the exact fail-open the equity/futures/crypto cost paths already
    # close ("a cost is a charge"). Measured: ``{"commission": -1.0}`` turned a
    # 0.693 stressed return into 1.197, and the combined stressor with a
    # negative average multiplier inflated the book the same way. A ``nan``/
    # ``inf`` multiplier makes the stressed series non-finite; it happens to
    # reach the no-evidence tuple only by accident of propagation, so it is
    # guarded explicitly here for the same reason and to keep the contract
    # independent of downstream arithmetic. A ``bool`` or a non-numeric value
    # is not a multiplier at all. The fail-closed result is the no-evidence
    # tuple keyed by the supplied multipliers -- identical to the non-finite
    # input path above -- so a caller gating on any stressed metric fails
    # closed. For every finite, non-negative multiplier the arithmetic is
    # bit-identical to before: this guard only short-circuits the degenerate
    # cases. See tests/test_statistics.py::TestStressedCostTest.
    #
    # A huge ``int`` multiplier (``10**400``, reachable from a YAML integer
    # or an env-override ``int()`` parse, both arbitrary-precision) passes
    # the ``isinstance`` screen below but crashes ``np.isfinite`` with
    # ``TypeError``, raising out of a guard whose contract is to fail
    # closed -- the same operand class ``validate_strategy`` and
    # ``capacity_estimate`` already screen with a guarded conversion.
    # ``_mult_finite`` is that guard here: a screened value ``np.isfinite``
    # cannot even represent is not a finite multiplier, so it fails closed
    # like every other degenerate case. For every representable finite
    # multiplier the result is bit-identical.
    def _mult_finite(value: object) -> bool:
        try:
            return bool(np.isfinite(value))
        except (TypeError, OverflowError, ValueError):
            return False

    for mult in stress_multipliers.values():
        valid_mult = (
            not isinstance(mult, bool)
            and isinstance(mult, (int, float, np.integer, np.floating))
            and _mult_finite(mult)
            and mult >= 0.0
        )
        if not valid_mult:
            return (
                {f"stressed_{k}_sharpe": 0.0 for k in stress_multipliers}
                | {f"stressed_{k}_return": 0.0 for k in stress_multipliers}
                | {"stressed_combined_sharpe": 0.0, "stressed_combined_return": 0.0}
            )

    results = {}
    for name, mult in stress_multipliers.items():
        stressed_costs = base_costs * mult
        stressed_returns = base_returns - stressed_costs
        results[f"stressed_{name}_sharpe"] = sharpe_ratio(stressed_returns)
        results[f"stressed_{name}_return"] = _fail_closed_annualized_mean(stressed_returns)

    # Combined stress
    total_stress = (
        sum(stress_multipliers.values()) / len(stress_multipliers) if stress_multipliers else 0.0
    )
    combined_costs = base_costs * total_stress
    combined_returns = base_returns - combined_costs
    results["stressed_combined_sharpe"] = sharpe_ratio(combined_returns)
    results["stressed_combined_return"] = _fail_closed_annualized_mean(combined_returns)

    return results


def capacity_estimate(
    returns: np.ndarray,
    adv: float,
    max_participation: float = 0.1,
    impact_model: Optional[callable] = None,  # noqa: UP045 -- `callable \| None` raises TypeError at annotation-evaluation time
) -> dict[str, float]:
    """
    Estimate strategy capacity based on market impact.

    Args:
        returns: Strategy returns at current scale
        adv: Average daily volume (shares or contracts)
        max_participation: Max participation rate (fraction of ADV)
        impact_model: Function (participation_rate) -> impact_bps

    Returns:
        Dictionary with capacity estimates
    """
    # Degenerate-input guard. Capacity is a claim about how much capital the
    # strategy can take before its edge decays, and it is only defined when
    # there is a return series to measure that edge from:
    #
    # * an empty ``returns`` is the fetcher's documented "no data" path
    #   (fetcher.py:196 returns an empty frame per symbol on a fetch failure,
    #   and a runner that passes every symbol through the engine hands that
    #   empty panel straight here). Without a guard the function walks into
    #   the binary search anyway: ``current_sharpe`` is 0.0 (the
    #   ``sharpe_ratio`` empty-series convention), but the search still
    #   converges to ``max_participation_rate ~= 0.1`` and
    #   ``estimated_max_aum ~= adv * 0.1`` -- a **positive capacity claim
    #   manufactured from no data**, exactly the silent-void failure the
    #   fail-closed convention exists to prevent.
    # * a non-finite return (the H58/H61/H62 input class -- an `inf`, a
    #   `-inf` or a `nan` reaching a pure function that has no caller to
    #   filter for it) is not a missing value, it is an impossible return.
    #   ``sharpe_ratio`` already fails closed to 0.0 on it, but the binary
    #   search still converges to a positive participation rate and the
    #   function reports a capacity it cannot justify. Under
    #   ``pytest -W error`` the reduction of a non-finite series also raises
    #   ``RuntimeWarning: invalid value encountered in subtract`` out of a
    #   function every caller treats as returning a dict.
    #
    # The fail-closed result is the no-capacity tuple: zero current Sharpe,
    # zero participation, zero AUM, zero Sharpe at the (non-existent) max
    # AUM. A caller gating on ``estimated_max_aum`` fails closed, and a
    # caller iterating the keys sees no capacity rather than a fabricated
    # one. For every finite, non-empty input the arithmetic is
    # bit-identical to before: the guard only short-circuits the degenerate
    # cases. See tests/test_statistics.py::TestCapacityEstimate.
    returns = np.asarray(returns, dtype=float)
    if returns.size == 0 or not np.all(np.isfinite(returns)):
        return {
            "current_sharpe": 0.0,
            "max_participation_rate": 0.0,
            "estimated_max_aum": 0.0,
            "sharpe_at_max_aum": 0.0,
        }

    # Scalar-operand guard. ``adv`` and ``max_participation`` are the two
    # numbers that *scale* the capacity claim: ``estimated_max_aum`` is
    # ``max_participation_rate * adv * 100`` and ``max_participation_rate``
    # is bounded by ``max_participation`` in the binary search. The §H81
    # guard above screens ``returns`` only, so a caller that hands in a
    # degenerate scalar got a fabricated claim instead of a rejection:
    #
    # * a non-finite ``adv`` (the H58/H61/H62 input class -- an ``inf``, a
    #   ``-inf`` or a ``nan`` reaching a pure function that has no caller to
    #   filter for it) is not a missing volume, it is an impossible one.
    #   ``max_participation_rate * adv * 100`` is then ``inf`` or ``nan``,
    #   so the function reports a capacity of ``inf`` or ``nan`` -- an
    #   answer with no finite meaning. Under ``pytest -W error`` a ``nan``
    #   also raises ``RuntimeWarning: invalid value encountered in
    #   multiply`` out of a function every caller treats as returning a
    #   dict. The fetcher's "no data" path returns an empty panel, not a
    #   non-finite ADV, so this is reachable from a misconfiguration rather
    #   than from a live failure -- but it is reachable from the public API
    #   with no caller-side filtering.
    # * a negative ``adv`` or ``max_participation`` is a sign error in the
    #   caller's intent and manufactures a **negative** capacity claim:
    #   ``estimated_max_aum`` comes back negative, i.e. the strategy is
    #   claimed to hold negative capital. A negative AUM is nonsense in the
    #   same way a negative cost is (§H83): it is the opposite of the thing
    #   the function is supposed to estimate.
    #
    # The valid domain keeps ``0.0`` for both: ``adv == 0.0`` is a real,
    # measured boundary (a symbol with no volume cannot be traded, so its
    # capacity is zero -- the existing ``test_zero_adv_yields_zero_aum``
    # contract pins it) and ``max_participation == 0.0`` is the degenerate
    # search window that returns a zero participation rate. Both are finite
    # and non-negative, so they pass; everything else degenerate fails
    # closed to the no-capacity tuple. For every finite, non-negative input
    # the arithmetic is bit-identical to before: this guard only
    # short-circuits the degenerate cases. See
    # tests/test_statistics.py::TestCapacityEstimate.
    def _finite_scalar(value: object) -> bool:
        try:
            return bool(np.isfinite(value))
        except (TypeError, OverflowError, ValueError):
            return False

    def _finite_non_negative_scalar(value: object) -> bool:
        return (
            not isinstance(value, bool)
            and isinstance(value, (int, float, np.integer, np.floating))
            and _finite_scalar(value)
            and value >= 0.0
        )

    if not (_finite_non_negative_scalar(adv) and _finite_non_negative_scalar(max_participation)):
        return {
            "current_sharpe": 0.0,
            "max_participation_rate": 0.0,
            "estimated_max_aum": 0.0,
            "sharpe_at_max_aum": 0.0,
        }

    if impact_model is None:
        # Simple square-root impact model
        def impact_model(p):
            return 10 * np.sqrt(p / 0.01)  # 10 bps at 1% ADV

    current_sharpe = sharpe_ratio(returns)
    results = {"current_sharpe": current_sharpe}

    # Estimate max AUM before Sharpe decays by 50%
    target_sharpe = current_sharpe * 0.5

    # Binary search for max participation
    low, high = 0.0, max_participation
    for _ in range(20):
        mid = (low + high) / 2
        impact_bps = impact_model(mid)
        # Rough adjustment: reduce returns by impact
        adjusted_returns = returns - impact_bps / 10000
        adj_sharpe = sharpe_ratio(adjusted_returns)
        if adj_sharpe >= target_sharpe:
            low = mid
        else:
            high = mid

    max_participation_rate = (low + high) / 2
    max_aum = max_participation_rate * adv * 100  # Assuming price ~100 for conversion

    results["max_participation_rate"] = max_participation_rate
    results["estimated_max_aum"] = max_aum
    results["sharpe_at_max_aum"] = sharpe_ratio(
        returns - impact_model(max_participation_rate) / 10000
    )

    return results


def _no_comparison() -> dict[str, float]:
    """The result returned when no comparison can be made.

    Every field is the "no evidence" value: a zero information ratio, a zero
    alpha and beta, a zero t-statistic, a p-value of 1.0 (never significant)
    and a zero win rate. A caller gating on any of these therefore fails
    closed; nothing here can manufacture a pass.
    """
    return {
        "information_ratio": 0.0,
        "alpha_annualized": 0.0,
        "beta": 0.0,
        "alpha_t_stat": 0.0,
        "alpha_p_value": 1.0,
        "alpha_p_value_one_sided": 1.0,
        "win_rate": 0.0,
        "excess_return_annual": 0.0,
        "excess_vol_annual": 0.0,
    }


def benchmark_significance_gate(
    p_value: float,
    information_ratio: float,
    max_p_value: float = 0.05,
) -> bool:
    """
    Evaluate the benchmark-significance gate in the direction of the hypothesis.

    The published gate was ``p < max_p_value`` on a **two-sided** t-test of the
    excess returns, which is direction-blind: a significantly *negative* alpha
    (the strategy being significantly **worse** than the benchmark) satisfies it
    exactly as a significantly positive one does. H34 re-specifies the gate so
    that a pass requires the strategy to be significantly **better** than the
    benchmark:

    * the pre-registered significance level is kept (``p_value`` is the
      two-sided p-value and must still be below ``max_p_value``), and
    * the direction of the excess return is added as an explicit requirement
      (``information_ratio > 0``; the information ratio has the sign of the mean
      excess return, i.e. the sign of the t-statistic the p-value is computed
      from).

    The gate can therefore only ever *remove* a pass, never manufacture one:
    it is the conjunction ``p < max_p_value AND excess return > 0``, which is
    the one-sided test of ``H1: alpha > 0`` at the same 5% two-sided level
    (i.e. a one-sided test at 2.5%).

    Args:
        p_value: Two-sided p-value of the t-test on the excess returns
        information_ratio: Information ratio of the excess returns
        max_p_value: Pre-registered significance level of the gate

    Returns:
        True only if the strategy is significantly better than the benchmark
    """

    # Degenerate-operand guard. The gate is a conjunction of two inequalities,
    # so it is only defined when BOTH operands are real numbers in the domain
    # their meaning requires. The two operands the gate compares
    # (``p_value`` and ``information_ratio``) were already guarded before this
    # block was written (§H34, tests/test_benchmark_gate_contract.py), but the
    # third operand -- the threshold the p-value is compared AGAINST -- was not:
    # it was the last unguarded input to a published gate, the same class of
    # defect §H84 found one guard over in the CostModel.
    #
    # * a non-finite ``max_p_value`` (the H58/H61/H62 input class -- an
    #   ``inf``, a ``-inf`` or a ``nan`` reaching a published gate that has no
    #   caller to filter for it) is not a significance level. ``float(p_value)
    #   < inf`` is True for every finite p-value, so an ``inf`` threshold
    #   manufactures a PASS for any strategy that already clears the direction
    #   half -- the gate becomes a direction check with no significance floor,
    #   i.e. it admits a comparison at p = 0.9999 as long as the excess return
    #   is positive. A ``nan`` compares unordered, so ``p < nan`` is False and
    #   the gate silently rejects everything; a ``-inf`` does the same. All
    #   three are answers with no finite meaning, and the first one is a
    #   fabricated pass rather than a rejection.
    # * a ``max_p_value`` outside (0, 1] is not a probability. ``max_p_value <=
    #   0`` makes ``p < max_p_value`` False for every p in [0, 1], so the gate
    #   rejects everything -- harmless in itself, but it is the degenerate
    #   boundary, and a caller who meant to pass a percentage (50 rather than
    #   0.5) gets a gate that can never pass instead of a clear rejection.
    #   ``max_p_value > 1`` loosens the significance floor past certainty: at
    #   1.5 the gate accepts p = 1.4, and since every published p-value is in
    #   [0, 1] the comparison is then ``p < 1.5`` for all of them, so the
    #   significance half of the conjunction drops out entirely and the gate
    #   reduces to ``information_ratio > 0`` -- a direction check with no
    #   statistical content, i.e. a vacuous gate of exactly the kind §H35
    #   exists to close.
    #
    # The valid domain keeps ``max_p_value == 1.0`` (the gate then accepts any
    # p-value up to certainty and is the correct answer at 100% confidence)
    # and rejects everything else degenerate. The fail-closed result is
    # ``False``: a caller gating on the boolean fails closed, and no
    # significance claim can be manufactured out of a bad threshold. For every
    #   input in the valid domain the arithmetic is bit-identical to before: this
    #   block only short-circuits the degenerate cases. See
    #   test_benchmark_gate_contract.py, the threshold-operand half of the
    #   §H34 gate contract.
    # Bool operands are not probabilities/ratios: ``bool`` is an ``int``
    # subclass (and ``np.bool_`` likewise coerces), so ``False`` read as a
    # p-value of 0.0 and ``True`` as a threshold/IR of 1.0 -- manufactured
    # passes. Reject them in every position, as the ``validate_strategy``
    # threshold guard does; valid numeric inputs are unchanged.
    #
    # Non-real / non-scalar operands fail closed the same way. The guards
    # below call ``np.isfinite`` / ``float()`` directly, so a ``str``,
    # ``None``, a list or non-0-d array, a complex, a ``Decimal`` or a
    # ``Fraction`` used to raise ``TypeError`` out of a gate whose contract
    # is to fail closed on degenerate inputs (measured first-hand:
    # ``benchmark_significance_gate("0.01", 1.0, 0.05)`` raised instead of
    # returning ``False``). A 0-d numeric ndarray is the one non-scalar
    # shape ``float()`` has always accepted here, so it stays valid;
    # everything else must be an ``int``/``float``/numpy real scalar. A
    # huge ``int`` (``10**400``) passes the type check but overflows
    # ``float()``, so the conversion is guarded too.
    def _is_real_scalar(value: object) -> bool:
        if isinstance(value, (bool, np.bool_)):
            return False
        if isinstance(value, (int, float, np.integer, np.floating)):
            return True
        return isinstance(value, np.ndarray) and value.ndim == 0 and value.dtype.kind in "fiu"

    if not all(_is_real_scalar(value) for value in (p_value, information_ratio, max_p_value)):
        return False
    try:
        p_value_f = float(p_value)
        information_ratio_f = float(information_ratio)
        max_p_value_f = float(max_p_value)
    except OverflowError:
        return False
    if not (np.isfinite(max_p_value_f) and 0.0 < max_p_value_f <= 1.0):
        return False
    if not (
        np.isfinite(p_value_f) and 0.0 <= p_value_f <= 1.0 and np.isfinite(information_ratio_f)
    ):
        return False
    return bool(p_value_f < max_p_value_f and information_ratio_f > 0.0)


def compare_to_benchmark(
    strategy_returns: np.ndarray | pd.Series,
    benchmark_returns: np.ndarray | pd.Series,
    risk_free: float = 0.0,
    periods_per_year: int = 252,
) -> dict[str, float]:
    """
    Compare strategy to benchmark with statistical tests.

    Both series are **return** series. A multi-symbol benchmark is reduced to
    its equal-weighted return series; passing price *levels* instead of
    returns mixes units and makes every statistic below meaningless.

    ``alpha_p_value`` is the **two-sided** p-value and is the statistic the
    published benchmark-significance gate is built on (see
    :func:`benchmark_significance_gate`). ``alpha_p_value_one_sided`` is an
    **informational** view of the same comparison and is deliberately NOT the
    gate's statistic: a one-sided test at level 0.05 is a two-sided test at
    0.10, so it is strictly *looser* than the published gate and would admit
    passes the gate rejects. It is kept because it is a useful diagnostic, and
    it must never be substituted for the gate.

    **The result does not depend on the container the caller passes.** A
    ``pandas.Series`` and a ``numpy.ndarray`` holding the same numbers
    produce bit-identical values for all nine keys: both sides are reduced
    to float numpy arrays before any statistic is computed. The excess
    volatility is taken with an explicit ``ddof=0`` (the population standard
    deviation), so the information ratio is a property of the data and not
    of the caller's container -- ``pandas.Series.std()`` defaults to
    ``ddof=1`` while ``numpy.ndarray.std()`` defaults to ``ddof=0``, and the
    two differ by exactly ``sqrt(n / (n - 1))``.

    Args:
        strategy_returns: Strategy return series
        benchmark_returns: Benchmark return series
        risk_free: Risk-free rate (annual), a scalar
        periods_per_year: Periods per year for annualization

    Returns:
        Dictionary with comparison metrics
    """
    # ``risk_free`` is used as a scalar in the CAPM alpha below. A
    # non-scalar (e.g. a boolean mask passed positionally) would silently
    # turn ``alpha_annualized`` into an array instead of a float, so it is
    # rejected loudly here rather than propagated.
    if np.ndim(risk_free) != 0:
        raise TypeError(
            "risk_free must be a scalar annual rate; got "
            f"{type(risk_free).__name__} with ndim={np.ndim(risk_free)}. "
            "Pass it as the keyword argument `risk_free=`."
        )
    risk_free = float(risk_free)

    # Finite-scalar guard on ``risk_free``. It is the subtrahend in the CAPM
    # alpha (``risk_free / periods_per_year``), so a non-finite rate (an
    # ``inf``/``-inf``/``nan`` reaching a pure function that has no caller to
    # filter for it) makes ``alpha_annualized`` ``nan`` while ``beta``,
    # ``information_ratio``, ``alpha_p_value`` and ``win_rate`` stay finite --
    # an internally inconsistent result that silently voids every gate reading
    # ``alpha_annualized``, and under ``pytest -W error`` the ``inf`` case
    # raises ``RuntimeWarning: invalid value encountered in scalar subtract``.
    # This is the same fail-closed class as the ``periods_per_year`` guard
    # below. It fails closed to ``_no_comparison()``; for every finite
    # ``risk_free`` the arithmetic is bit-identical to before.
    if not np.isfinite(risk_free):
        return _no_comparison()

    # Scalar-operand guard on the annualization factor. ``periods_per_year``
    # appears in THREE places below -- it divides the risk-free rate inside
    # the CAPM alpha (``risk_free / periods_per_year``), scales the excess
    # volatility by ``sqrt(periods_per_year)`` and multiplies the mean excess
    # by ``periods_per_year`` -- so a degenerate count is not a single
    # division but a set of independent failures, and the same input class
    # Cycle 157 closed one guard over in ``sharpe_ratio`` (which this
    # function calls for nothing, but whose sibling term it shares):
    #
    # * ``periods_per_year == 0`` made ``risk_free / 0`` raise
    #   ``ZeroDivisionError`` out of a function every caller treats as
    #   returning a dict (measured: ``compare_to_benchmark(..., 0)`` ->
    #   ``ZeroDivisionError: division by zero``);
    # * a negative count made ``sqrt(negative)`` emit ``nan`` (plus a
    #   ``RuntimeWarning: invalid value encountered in sqrt``), which then
    #   propagated through the annualized excess return and volatility, so
    #   the function returned a dict carrying ``nan`` alongside finite
    #   fields -- an internally inconsistent result that silently voided
    #   every gate reading those keys;
    # * a ``nan``/``inf`` count likewise poisoned the result, and under
    #   ``pytest -W error`` the sqrt warning became an error.
    #
    # ``periods_per_year`` is a bare ``int`` parameter no caller can filter
    # on its own (the default ``252`` is the only value any in-tree runner
    # passes -- 30+ call sites across the ``run_*.py`` corpus all use the
    # default), so it fails closed to ``_no_comparison()`` -- the same
    # no-evidence tuple the empty-series and the too-few-observations paths
    # return -- rather than raising or returning ``nan``. For every finite
    # positive count the arithmetic is bit-identical to before: this guard
    # only short-circuits the degenerate cases. See
    # tests/test_statistics.py::TestCompareToBenchmarkDegeneratePeriodsPerYear.
    #
    # Non-real / non-scalar counts fail closed the same way. The guard used
    # to call ``np.isfinite(periods_per_year)`` directly, so a ``str``,
    # ``None``, a list or non-0-d array, a complex, a ``Decimal`` or a
    # ``Fraction`` raised ``TypeError`` out of a function every caller treats
    # as returning a dict, a 1-element array silently produced array-valued
    # result fields, and ``True`` was silently accepted as a count of 1
    # (measured first-hand). A 0-d numeric ndarray is the one non-scalar
    # shape the arithmetic has always accepted, so it stays valid; a huge
    # ``int`` passes the type screen but overflows ``float()``, so the
    # conversion is guarded too. The conversion is used only for the guard:
    # valid inputs keep their original type in the arithmetic below, so
    # every representable finite positive count is bit-identical to before.
    # The documented ``risk_free`` non-scalar ``TypeError`` above is
    # untouched and still raised before this guard runs.
    def _is_real_scalar(value: object) -> bool:
        if isinstance(value, (bool, np.bool_)):
            return False
        if isinstance(value, (int, float, np.integer, np.floating)):
            return True
        return isinstance(value, np.ndarray) and value.ndim == 0 and value.dtype.kind in "fiu"

    if not _is_real_scalar(periods_per_year):
        return _no_comparison()
    try:
        periods_per_year_f = float(periods_per_year)
    except OverflowError:
        return _no_comparison()
    if not np.isfinite(periods_per_year_f) or periods_per_year_f <= 0:
        return _no_comparison()

    # A multi-symbol benchmark (e.g. a DataFrame slice of a futures
    # universe) is reduced to a single series by averaging across symbols,
    # so the comparison is against the equal-weighted benchmark return.
    # Without this, `excess = strat - bench` raises "The truth value of a
    # Series is ambiguous" on the boolean-mask expressions below.
    if isinstance(benchmark_returns, pd.DataFrame):
        benchmark_returns = benchmark_returns.mean(axis=1)
    elif not isinstance(benchmark_returns, pd.Series):
        arr = np.asarray(benchmark_returns, dtype=float)
        benchmark_returns = arr.mean(axis=1) if arr.ndim > 1 else arr

    # The strategy side is reduced the SAME way: a multi-symbol strategy (a
    # DataFrame panel, or a 2-D ndarray whose columns are per-symbol return
    # series) is averaged across symbols to its equal-weighted portfolio
    # return series, symmetric with the benchmark reduction above. The
    # benchmark side already carried this guard; the strategy side did not, so
    # a 2-D ``strategy_returns`` broadcast against the 1-D benchmark in
    # ``excess = strat - bench``, ``stats.ttest_1samp`` then returned an ARRAY
    # ``t_stat``, and ``if t_stat > 0`` raised an opaque ``ValueError: The truth
    # value of an array with more than one element is ambiguous`` out of a
    # function every caller treats as returning a dict. That is the same
    # degenerate-shape class ``regime_analysis`` (a non-1-D ``returns``) and
    # ``parameter_sensitivity`` (a non-2-D ``returns``) already fail closed on,
    # and the same shape a caller reaches with no caller-side filtering by
    # passing a ``prices``/result DataFrame slice as the strategy. A 1-D array
    # or ``pd.Series`` is returned unchanged (the ``ndim > 1`` test is False),
    # so every valid 1-D input is bit-identical to before.
    if isinstance(strategy_returns, pd.DataFrame):
        strategy_returns = strategy_returns.mean(axis=1)
    elif not isinstance(strategy_returns, pd.Series):
        strat_arr = np.asarray(strategy_returns, dtype=float)
        strategy_returns = strat_arr.mean(axis=1) if strat_arr.ndim > 1 else strat_arr

    # Both sides are reduced to plain float numpy arrays ONCE, here. Every
    # statistic below is then a function of the data alone and not of the
    # container the caller happened to pass:
    #
    # * `pandas.Series.std()` defaults to ddof=1 (sample) while
    #   `numpy.ndarray.std()` defaults to ddof=0 (population), so the
    #   excess volatility -- and with it the information ratio -- used to
    #   depend on the caller's container;
    # * `pandas.Series.mean()` is a *different reduction* from
    #   `numpy.ndarray.mean()` whenever pandas is built with bottleneck
    #   (bottleneck's nansum is not numpy's pairwise sum), so
    #   `alpha_annualized` was container-dependent too;
    # * `pandas.Series - pandas.Series` aligns on the INDEX, while
    #   `ndarray - ndarray` subtracts POSITIONALLY, so the excess series
    #   used to be built differently depending on the container.
    #
    # The function has always aligned the two sides by LENGTH (tail
    # alignment, `min_len` below), so the positional subtraction is the
    # consistent reading of its contract; the index alignment was never
    # what the length alignment meant.
    strat = np.asarray(strategy_returns, dtype=float)
    bench = np.asarray(benchmark_returns, dtype=float)

    # Shape guard: both sides must be 1-D after the multi-symbol reduction
    # above. A per-observation comparison pairs every strategy return with the
    # benchmark return at the same position, so it is only defined on two 1-D
    # series of observations:
    #
    # * a scalar (0-D) ``strategy_returns`` or ``benchmark_returns`` -- e.g. a
    #   single ``float`` handed in positionally -- leaves ``strat``/``bench``
    #   0-D (the ``ndim > 1`` reduction above does not fire), so
    #   ``len(strat)`` raises ``TypeError: len() of unsized object`` out of a
    #   function every caller treats as returning a dict (reproduced under
    #   ``-W error``: ``compare_to_benchmark(0.01, bench)`` and
    #   ``compare_to_benchmark(strat, 0.01)`` both raised);
    # * a >= 3-D input (e.g. a ``(date, symbol, field)`` panel) is reduced once
    #   by ``mean(axis=1)`` to 2-D, and the tail alignment then broadcasts a 2-D
    #   ``strat`` against a 1-D ``bench`` (or vice versa), so the boolean-mask
    #   row filter and the ``excess = strat - bench`` subtraction raise
    #   ``ValueError: operands could not be broadcast together`` (reproduced
    #   under ``-W error`` with a ``(2, 2, 3)`` array on either side).
    #
    # A 2-D (multi-symbol) input is reduced to 1-D by the ``mean(axis=1)`` block
    # above, so it is unaffected and its existing behaviour is bit-identical.
    # The fail-closed result is ``_no_comparison()`` -- the same no-evidence
    # tuple the empty-series and too-few-observations paths return -- so a caller
    # gating on any field fails closed rather than catching an opaque exception.
    # This matches the shape guards in the sibling functions ``regime_analysis``
    # (returns/labels must be 1-D) and ``parameter_sensitivity`` (returns must be
    # 2-D), where a non-1-D input fails closed rather than raising. See
    # tests/test_statistics.py::TestCompareToBenchmarkDegenerate.
    if strat.ndim != 1 or bench.ndim != 1:
        return _no_comparison()

    # Align
    min_len = min(len(strat), len(bench))
    if min_len == 0:
        # `x[-0:]` is the whole array, so an empty side must be handled
        # before the tail alignment below.
        return _no_comparison()
    strat = strat[-min_len:]
    bench = bench[-min_len:]

    # Drop the aligned rows where either side is non-finite. `np.cov`/`np.var`
    # do not skip NaN, so a single NaN leaves `alpha_annualized`, `beta` and
    # `alpha_p_value` NaN while `information_ratio` and `win_rate` stay
    # finite -- an internally inconsistent result that silently voids any
    # gate reading those fields. The mask is pair-wise (a row is dropped if
    # EITHER side is non-finite) and is applied to the tail-aligned inputs,
    # so for a finite input the computation is bit-identical to before.
    #
    # The mask is `isfinite`, not `isnan`: an `inf` or `-inf` is *not* a
    # missing value, it is an impossible return, and `isnan` lets it through.
    # An inf survives the filter, then `excess.mean()` is inf,
    # `np.cov`/`np.var` turn `alpha_annualized` and `beta` into NaN and
    # `excess.std()` into NaN, so the result is internally inconsistent --
    # `win_rate` is a finite fraction of the surviving rows, `excess_return_annual`
    # is inf, and `alpha_p_value` is the default 1.0 -- which is exactly the
    # class of silent void this filter exists to prevent. See
    # tests/test_statistics.py::TestCompareToBenchmark::test_non_finite_rows_are_dropped.
    valid = np.isfinite(strat) & np.isfinite(bench)
    if not valid.all():
        strat = strat[valid]
        bench = bench[valid]

    # Excess returns -- a numpy array with an EXPLICIT ddof on every
    # standard deviation below, so the convention is the library's and not
    # the container's.
    excess = strat - bench

    if len(excess) < 2:
        # Fewer than two paired observations: `np.cov(..., ddof=1)` is
        # undefined and `stats.ttest_1samp` is degenerate.
        return _no_comparison()

    # Information ratio. The excess volatility is the POPULATION standard
    # deviation of the excess returns (ddof=0), the same convention as
    # `numpy.ndarray.std()` and as this module's `sharpe_ratio`; it is
    # stated explicitly so it cannot drift with the caller's container.
    #
    # The guard is `np.isfinite(excess_std) and excess_std > 1e-15`, not
    # `excess_std > 0`: a near-constant excess series has a standard
    # deviation of ~1e-19 from float noise rather than exactly 0.0, so the
    # old guard did NOT fire and the function divided the mean excess by
    # ~1e-19, emitting a garbage information ratio of ~7.3e16 where
    # `sharpe_ratio` (which carries the same 1e-15 tolerance) reports 0.0
    # for the same input -- a cross-module disagreement on an input the
    # record actually contains (any benchmark whose bars move by less than
    # ~1e-8 per bar, e.g. a flat book, a synthetic fixture, or a benchmark
    # series whose prices are constant to float precision). A non-finite
    # excess standard deviation (the series carries an `inf`, `-inf` or
    # `nan` -- the H58/H61 input class, reachable whenever a runner builds
    # a return series from `prices.pct_change()` and a price crosses zero
    # or a roll gap is unbounded) compares unordered, so `inf > 0` is True
    # and the old guard did NOT fire either, leaving `excess.mean()`
    # (inf or nan) divided by a nan std and emitting `nan`. Both now
    # report 0.0 for every non-finite input. For every finite input the
    # arithmetic is bit-identical to before. See
    # tests/test_statistics.py::TestCompareToBenchmark.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        with np.errstate(invalid="ignore", divide="ignore"):
            excess_std = float(excess.std(ddof=0))
    ir = (
        excess.mean() / excess_std * np.sqrt(periods_per_year)
        if np.isfinite(excess_std) and excess_std > 1e-15
        else 0.0
    )

    # Alpha / Beta (CAPM). beta is the OLS regression slope of strategy
    # returns on benchmark returns, cov(S, B) / var(B) with a CONSISTENT
    # ddof on both terms. np.cov defaults to ddof=1 (sample) while np.var
    # defaults to ddof=0 (population); mixing them inflates beta by
    # n/(n-1) relative to the OLS slope (np.polyfit / scipy.stats.linregress).
    # With a consistent ddof=1, beta is the OLS slope and alpha reduces to
    # the OLS intercept (mean(S) - beta * mean(B)), net of the risk-free
    # term, which is the standard CAPM alpha.
    # The guard is `np.isfinite(bench_std) and bench_std > 1e-15`, not
    # `bench_std > 0`: a near-constant benchmark has a population standard
    # deviation of ~1e-19 from float noise rather than exactly 0.0, so the
    # old guard did NOT fire and the function divided cov(S,B) by a ~1e-19
    # variance, emitting a garbage beta (~1.03) and a garbage alpha where
    # the information ratio and t-test guards above (which carry the same
    # 1e-15 tolerance) both report 0.0 -- a cross-statistic disagreement on
    # an input the record actually contains (any benchmark whose bars move
    # by less than ~1e-8 per bar, e.g. a flat book, a synthetic fixture, or
    # a benchmark series whose prices are constant to float precision). The
    # `np.isfinite` half is retained for symmetry with the two guards above
    # and as defense in depth; after the row filter every surviving bench
    # value is finite, so `bench_std` is finite whenever the function reaches
    # this block. For every finite input with bench_std > 1e-15 the
    # arithmetic is bit-identical to before. See
    # tests/test_statistics.py::TestCompareToBenchmark.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        with np.errstate(invalid="ignore", divide="ignore"):
            bench_std = float(bench.std(ddof=0))
    if np.isfinite(bench_std) and bench_std > 1e-15:
        beta = np.cov(strat, bench, ddof=1)[0, 1] / np.var(bench, ddof=1)
        alpha = (
            strat.mean()
            - risk_free / periods_per_year
            - beta * (bench.mean() - risk_free / periods_per_year)
        )
        alpha_annual = alpha * periods_per_year
    else:
        beta = 0
        alpha_annual = 0

    # T-test for alpha. `stats.ttest_1samp` is two-sided by default, so its
    # p-value is direction-blind: a significantly *negative* alpha passes
    # ``p < max_p_value`` just as a significantly positive one does. The
    # one-sided p-value for ``H1: alpha > 0`` (strategy beats benchmark) puts
    # all of alpha in the upper tail when ``t_stat > 0`` and in the lower
    # tail otherwise, so it only passes when the excess return is both
    # significant *and* positive.
    #
    # The guard is the SAME 1e-15 tolerance as the information ratio above,
    # not the looser 1e-12 it used to carry: `stats.ttest_1samp` divides
    # the excess mean by its sample standard deviation, and a near-constant
    # excess series has a sample std of ~1e-19 from float noise rather than
    # exactly 0.0, so the old guard did NOT fire and the test reported a
    # wildly significant p-value (t ~ 1e16) on a series with no measurable
    # variation -- a false positive that would certify noise as a real edge.
    # Between 1e-15 and 1e-12 the two guards disagreed with each other (the
    # IR guard reported 0.0 while the t-test reported p ~ 0), so the
    # internally-consistent result for a constant series is the no-evidence
    # tuple: t_stat 0.0, p_value 1.0, one-sided 0.5. For every input with
    # excess_std > 1e-15 the arithmetic is bit-identical to before.
    if np.isfinite(excess_std) and excess_std > 1e-15:
        t_stat, p_value = stats.ttest_1samp(excess, 0)
        if t_stat > 0:
            alpha_p_value_one_sided = p_value / 2.0
        else:
            alpha_p_value_one_sided = 1.0 - p_value / 2.0
    else:
        t_stat, p_value = 0.0, 1.0
        alpha_p_value_one_sided = 0.5

    # Win rate
    win_rate = (excess > 0).mean()

    return {
        "information_ratio": ir,
        "alpha_annualized": alpha_annual,
        "beta": beta,
        "alpha_t_stat": t_stat,
        "alpha_p_value": p_value,
        "alpha_p_value_one_sided": alpha_p_value_one_sided,
        "win_rate": win_rate,
        "excess_return_annual": excess.mean() * periods_per_year,
        "excess_vol_annual": excess.std(ddof=0) * np.sqrt(periods_per_year),
    }


def statistical_power_analysis(
    effect_size: float,
    alpha: float = 0.05,
    power: float = 0.8,
    std: float = 1.0,
) -> int:
    """
    Compute required sample size for given effect size and power.

    Args:
        effect_size: Expected effect size (Cohen's d)
        alpha: Type I error rate
        power: Desired power (1 - Type II error)
        std: Standard deviation of outcome

    Returns:
        Required sample size per group. ``0`` when no sample size can be
        computed: the closed form divides by ``effect_size`` and takes
        ``norm.ppf`` of ``1 - alpha / 2`` and of ``power``, so any input that
        makes a denominator zero or a quantile non-finite emits ``inf`` or
        ``nan`` and the ``int(np.ceil(...))`` cast raises ``OverflowError`` on
        ``inf`` and ``ValueError`` on ``nan`` -- an unhandled exception out of
        a pure function that every caller treats as returning an ``int``.
    """
    from scipy.stats import norm

    # Degenerate-input guard. The closed form is only defined when every
    # operand is finite and strictly positive:
    #
    # * ``effect_size`` is the denominator. An exact zero (a flat effect, a
    #   synthetic fixture, a series with no measurable difference) makes the
    #   required sample size infinite; a negative one is a sign error in the
    #   caller's intent (the formula squares it away, silently answering the
    #   wrong question). Both fail closed.
    # * ``std`` is the other numerator factor. A non-positive or non-finite
    #   standard deviation carries no scale information.
    # * ``alpha`` must lie strictly inside (0, 1): ``norm.ppf(1 - alpha / 2)``
    #   is only finite there. ``alpha <= 0`` sends the argument to >= 1 (ppf of
    #   1 is +inf); ``alpha >= 1`` sends it to <= 0.5, and at exactly 1 the
    #   z-score is 0.0 (a finite but meaningless answer), while any value past
    #   1 makes the argument negative and ppf returns nan.
    # * ``power`` must lie strictly inside (0, 1): ``norm.ppf(power)`` is only
    #   finite there. ``power <= 0`` sends the argument to <= 0 (ppf of 0 is
    #   -inf); ``power >= 1`` sends it to >= 1 (ppf of 1 is +inf).
    #
    # A non-finite operand (the H58/H61/H62 input class -- an `inf`, a `-inf`
    # or a `nan` reaching a pure function that has no caller to filter for it)
    # is caught by ``np.isfinite`` rather than by an inequality alone: a nan
    # compares unordered, so ``nan > 0`` is False and an inequality-only guard
    # would walk straight into the division. The fail-closed value is ``0``:
    # no sample size can be justified, so a caller gating on ``n >= threshold``
    # fails closed, matching the way ``sharpe_ratio`` and
    # ``compare_to_benchmark`` fail closed on the same input classes.
    #
    # For every input in the valid domain the arithmetic is bit-identical to
    # before: this block only short-circuits the degenerate cases. See
    # tests/test_statistics.py::TestStatisticalPowerAnalysis.
    #
    # Non-real / non-scalar operands fail closed the same way, mirroring
    # ``benchmark_significance_gate``: the ``np.isfinite`` screen below used
    # to call ``np.isfinite`` directly on every operand, so a ``str``,
    # ``None``, a list or non-0-d array, a complex, a ``Decimal`` or a
    # ``Fraction`` raised ``TypeError`` out of a pure function whose contract
    # is to return ``0`` on degenerate inputs (measured first-hand:
    # ``statistical_power_analysis("0.5")`` raised instead of returning
    # ``0``), and a huge ``int`` (``10**400`` -- reachable from a YAML
    # integer or an env-override ``int()`` parse, both arbitrary-precision)
    # raised the same way, as in ``validate_strategy``. A bool operand
    # (``True`` effect size silently reading as ``1.0`` and returning a
    # sample size of 16) is not a real scalar either. A 0-d numeric ndarray
    # is the one non-scalar shape ``float()`` has always accepted here, so
    # it stays valid; everything else must be an ``int``/``float``/numpy real
    # scalar, and the ``float()`` conversion is guarded against overflow.
    def _is_real_scalar(value: object) -> bool:
        if isinstance(value, (bool, np.bool_)):
            return False
        if isinstance(value, (int, float, np.integer, np.floating)):
            return True
        return isinstance(value, np.ndarray) and value.ndim == 0 and value.dtype.kind in "fiu"

    if not all(_is_real_scalar(value) for value in (effect_size, alpha, power, std)):
        return 0
    try:
        effect_size_f = float(effect_size)
        alpha_f = float(alpha)
        power_f = float(power)
        std_f = float(std)
    except OverflowError:
        return 0
    if not (
        np.isfinite(effect_size_f)
        and effect_size_f > 0
        and np.isfinite(std_f)
        and std_f > 0
        and np.isfinite(alpha_f)
        and 0.0 < alpha_f < 1.0
        and np.isfinite(power_f)
        and 0.0 < power_f < 1.0
    ):
        return 0

    z_alpha = norm.ppf(1 - alpha_f / 2)
    z_beta = norm.ppf(power_f)
    n = 2 * ((z_alpha + z_beta) * std_f / effect_size_f) ** 2
    return int(np.ceil(n))


def _validate_strategy_fail_closed(trades: pd.DataFrame) -> dict[str, Any]:
    """Fail-closed result for degenerate validate_strategy inputs.

    Every evidence gate fails; the drawdown gate passes (no exposure => no
    drawdown). This is the same result returned for empty and non-finite
    return series.
    """
    n_trades = len(trades) if trades is not None else 0
    return {
        "sharpe": 0.0,
        "sharpe_pass": False,
        "n_trades": n_trades,
        "trades_pass": False,
        "profit_factor": 1.0,
        "profit_factor_pass": False,
        "max_drawdown": 0.0,
        "drawdown_pass": True,
        "walkforward_stability": 0.0,
        "walkforward_pass": False,
        "param_stability": 0.0,
        "param_stability_pass": False,
        "annualized_return": 0.0,
        "annualized_volatility": 0.0,
        "total_return": 0.0,
        "all_pass": False,
    }


def validate_strategy(
    returns: np.ndarray | pd.Series | list | tuple,
    trades: pd.DataFrame | None,
    config: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    Comprehensive strategy validation against PROMPT_V2.md criteria.

    Args:
        returns: Net returns series (1-D array-like: list, tuple, ndarray, Series)
        trades: Trade DataFrame (None is treated as empty)
        config: Validation config with thresholds (None is treated as empty)

    Returns:
        Dictionary with pass/fail for each criterion
    """
    # Caller-type guards: None for trades/config are type violations.
    # Fail closed rather than raise, for consistency with the other
    # degenerate-input guards in this function.
    if trades is None:
        trades = pd.DataFrame()
    # The config *container* gets the same screen the threshold *entries*
    # below already have: ``config`` is a YAML-loaded mapping in every
    # in-tree caller (``run_baseline``/``run_experiment`` forward
    # ``CONFIG["validation"]`` straight through), so a section that parses
    # as a scalar/list/string (``validation: strict``, ``validation: 5``)
    # reaches ``{**defaults, **config}`` raw and raises
    # ``TypeError: ... object is not a mapping`` out of the gate whose
    # contract is to fail closed (reproduced first-hand for int/str/list/
    # float/bool/tuple containers). This is the container half of the same
    # defect class Cycle 621 closed for ``CostModel.futures_specs``: the
    # entries were screened, the container was not. Degrade a non-dict
    # container to ``{}`` -- the same tuple the ``config=None`` case already
    # returns (the default PROMPT_V2 thresholds apply; ``None`` is not a
    # dict either, so it takes this same path) -- via the same
    # ``isinstance(..., dict)`` screen the config/insider/CostModel layers
    # use. A real dict is merged unchanged, so every valid-domain config is
    # bit-identical.
    if not isinstance(config, dict):
        config = {}

    defaults = {
        "min_sharpe": 1.0,
        "min_trades": 200,
        "min_profit_factor": 1.3,
        "max_drawdown": 0.15,
        "min_walkforward_stability": 0.7,
        "min_param_stability": 0.8,
    }
    thresholds = {**defaults, **config}

    # Threshold-domain guard. The config keys merge over the defaults above
    # without any check, so a caller-supplied value replaces the default and
    # then feeds the downstream comparisons (`sharpe >=
    # thresholds["min_sharpe"]`, `max_dd >= -thresholds["max_drawdown"]`,
    # `n_trades >= thresholds["min_trades"]`, ...). Each threshold must be
    # in the domain its comparison requires:
    #
    # * ``min_sharpe``, ``min_profit_factor``,
    #   ``min_walkforward_stability``, ``min_param_stability``: any finite
    #   real (negative values are a legitimate caller loosening).
    # * ``max_drawdown``: a finite non-negative magnitude -- the drawdown
    #   gate compares ``max_dd >= -max_drawdown``, so ``max_drawdown =
    #   inf`` makes the gate vacuous (True for every series, including a
    #   losing one) and ``max_drawdown < 0`` makes it unsatisfiable.
    # * ``min_trades``: a non-negative integer (a trade count).
    #
    # A value outside its domain is not a threshold. Fail closed with the
    # same all-fail tuple the other degenerate-input guards in this
    # function return, mirroring the fail-closed pattern of the sibling
    # gates (benchmark_significance_gate, multiple_testing_correction).
    #
    # A huge ``int`` threshold (``10**400`` -- reachable from a YAML integer
    # or an env-override ``int()`` parse, both arbitrary-precision) passes
    # the ``isinstance`` screen below but crashes ``np.isfinite`` with
    # ``TypeError`` (and ``float()`` with ``OverflowError``), raising out of
    # a guard whose contract is to fail closed -- the same operand class
    # ``benchmark_significance_gate`` and ``sharpe_ratio`` already screen
    # with a guarded conversion. ``_is_finite_real`` is that guard here: a
    # screened value ``np.isfinite`` cannot even represent is not a finite
    # threshold, so it fails closed like every other degenerate case. For
    # every representable finite threshold the result is bit-identical.
    def _is_finite_real(value: object) -> bool:
        try:
            return bool(np.isfinite(value))
        except (TypeError, OverflowError):
            return False

    for key in (
        "min_sharpe",
        "min_profit_factor",
        "min_walkforward_stability",
        "min_param_stability",
    ):
        value = thresholds[key]
        if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
            return _validate_strategy_fail_closed(trades)
        if not _is_finite_real(value):
            return _validate_strategy_fail_closed(trades)
    min_trades_value = thresholds["min_trades"]
    if (
        isinstance(min_trades_value, bool)
        or not isinstance(min_trades_value, (int, np.integer))
        or min_trades_value < 0
    ):
        return _validate_strategy_fail_closed(trades)
    max_dd_value = thresholds["max_drawdown"]
    if (
        isinstance(max_dd_value, bool)
        or not isinstance(max_dd_value, (int, float, np.integer, np.floating))
        or not _is_finite_real(max_dd_value)
        or max_dd_value < 0
    ):
        return _validate_strategy_fail_closed(trades)

    # Chronological canonicalization, mirroring the engine/baselines policy
    # (backtest/engine.py, strategies/baselines.py): the cumprod /
    # expanding-max / first-half-vs-second-half code below compounds returns
    # in storage order, so a Series whose DatetimeIndex is descending or
    # shuffled silently validates the time-reversed path -- the walk-forward
    # halves swap, which can flip walkforward_pass on the same bars. Keep
    # first on duplicate labels, then sort; an ascending unique index and
    # every non-datetime input are unchanged (bit-identical).
    if (
        isinstance(returns, pd.Series)
        and isinstance(returns.index, pd.DatetimeIndex)
        and (returns.index.has_duplicates or not returns.index.is_monotonic_increasing)
    ):
        returns = returns[~returns.index.duplicated(keep="first")].sort_index()

    # Normalise returns to a 1-D float ndarray. This accepts list, tuple,
    # ndarray, Series, and any other array-like, matching the convention in
    # sibling functions (compare_to_benchmark, regime_analysis, ...).
    returns_arr = np.asarray(returns, dtype=float)

    # Shape guard: returns must be 1-D. A 2-D array (or higher) or a DataFrame
    # violates the documented contract and would produce ambiguous or wrong
    # results (e.g. a 2-D panel would be interpreted as a single long series,
    # or trigger ambiguous-truth errors on DataFrame comparisons). Fail closed
    # to the same all-fail tuple the empty/non-finite paths return, matching
    # regime_analysis (non-1-D) and parameter_sensitivity (non-2-D).
    if returns_arr.ndim != 1:
        return _validate_strategy_fail_closed(trades)

    # Convert to pandas Series for easier manipulation downstream
    returns = pd.Series(returns_arr)

    # Degenerate input guard: an empty return series cannot be annualized
    # (252 / len(returns) divides by zero) and yields no walk-forward folds,
    # so it must fail every evidence gate rather than crash.
    if len(returns) == 0:
        return _validate_strategy_fail_closed(trades)

    # Non-finite-input guard. A validation is only defined on a set of finite
    # returns, and the function used to walk straight into the arithmetic on
    # one:
    #
    # * a non-finite element (the H58/H61/H62 input class -- an `inf`, a
    #   `-inf` or a `nan` reaching a pure function that has no caller to filter
    #   for it) is not a missing value, it is an impossible return. It is
    #   reachable from the public API with no caller-side filtering: the engine
    #   builds its return series from ``prices.pct_change()``, and a zero or
    #   negative close (the H58 pathology) or an unbounded roll gap produces
    #   exactly this class; ``run_ts_momentum_experiment.py`` passes the
    #   fetched panel straight through ``validate_strategy``.
    #
    #   On an `inf` or `-inf` input the function raised
    #   ``RuntimeWarning: invalid value encountered in subtract`` out of
    #   ``returns.std()`` and, under ``pytest -W error``, that warning became
    #   an error out of a function every caller treats as returning a dict --
    #   the same silent-void failure the guards in ``sharpe_ratio`` (§H62),
    #   ``compare_to_benchmark`` (§H61/§H79), ``stressed_cost_test`` (§H60),
    #   ``capacity_estimate`` (§H81) and ``statistical_power_analysis`` (§H80)
    #   already close for the same input class.
    #   On a `nan` input the function did NOT raise: the reduction of a series
    #   carrying one `nan` emits the warning but returns `nan`, and every
    #   downstream statistic was `nan` too -- an internally inconsistent
    #   result that silently voided every gate reading these fields while
    #   ``sharpe_ratio`` (which the function calls for the shared Sharpe)
    #   reported ``0.0`` for the same input. The two implementations disagreed
    #   on an input the record actually contains, exactly the cross-module
    #   disagreement the contract in tests/test_engine_metric_agreement.py
    #   exists to catch.
    #
    # The fail-closed result is the same tuple the empty-series path returns:
    # every evidence gate fails, the drawdown gate passes (no exposure => no
    # drawdown), and the shared metrics are the boundary values the engine
    # reports for the same input (zero Sharpe, zero drawdown, infinite
    # Calmar-equivalent profit factor). A caller gating on any of them fails
    # closed, and the cross-module agreement contract holds on this input as
    # well as on the empty-series one. For every finite input the arithmetic
    # is bit-identical to before: this guard only short-circuits the
    # degenerate cases. See tests/test_statistics.py::TestValidateStrategy.
    if not np.all(np.isfinite(returns.to_numpy(dtype=float))):
        return _validate_strategy_fail_closed(trades)

    n_trades = len(trades)
    # The total return is the compound of the whole series, measured the same
    # way the engine measures it: as the LAST row of the cumulative product,
    # not as ``returns.prod()``. The two are bit-identical for a finite series
    # (measured: relative difference 0.0 over 200 series of length 2..11441,
    # including returns as large as +/-50%), but they differ on the boundary
    # the engine's guard exists for: a series whose tail carries a NaN.
    #
    # ``pandas.Series.prod()`` SKIPS NaN (it is a reduction with skipna=True
    # by default), so it silently drops the trailing NaN and reports the
    # compound of the bars before it; ``pandas.Series.cumprod()`` propagates
    # NaN, so its last row is NaN and the engine's ``equity.iloc[-1]`` is NaN
    # too. On that input the engine reports ``total_return = NaN`` and
    # ``annualized_return = -1.0`` (its guard fires on ``gross <= 0``), while
    # the old ``prod()`` form reported ``0.0`` and ``0.0`` -- the two
    # implementations disagreed on an input the record actually contains:
    # ``prices.pct_change()`` leaves a NaN in every symbol whose first
    # committed price is missing, and a trailing NaN survives into the
    # return series a runner feeds to ``validate_strategy``. The engine is
    # the side that had to move here (§H38 moved it for the total return),
    # because changing ``prod()`` instead would move every published
    # ``validation.total_return`` -- five of which are published.
    #
    # See tests/test_engine_metric_agreement.py, where the cross-module
    # agreement contract now holds across the NaN-tail regime as well.
    total_return = (1 + returns).cumprod().iloc[-1] - 1
    # The annualized return is the same statistic the engine computes in
    # ``VectorizedBacktester._calculate_metrics`` (engine.py:381-382), and the
    # two must agree for every input -- including the case the engine's guard
    # exists for. When the gross value ``1 + total_return`` is not strictly
    # positive the strategy has lost at least its entire capital (the equity
    # curve goes zero or negative, as the H58 contaminated families do), and a
    # fractional power of a non-positive base is undefined: ``(-0.86) **
    # (252/2514)`` is not a real number and numpy emits it as ``nan``. The
    # engine's convention is to report ``-1.0`` (-100% annualized) there, and
    # this function mirrors it exactly so the cross-module agreement contract
    # (tests/test_engine_metric_agreement.py) holds on both sides of zero.
    # See tests/test_engine_metric_agreement.py::TestSharedMetricAgreement.
    gross = 1.0 + total_return
    ann_return = (gross ** (252 / len(returns)) - 1) if gross > 0.0 else -1.0
    # Sample volatility (ddof=1, pandas convention) matches the engine's
    # ``VectorizedBacktester._calculate_metrics`` for every ``n >= 2`` (the
    # cross-module agreement convention pinned by
    # tests/test_engine_metric_agreement.py).  For a single observation the
    # sample std (ddof=1) divides by ``n - 1 == 0`` and pandas yields ``NaN``,
    # but the engine explicitly reports ``0.0`` there (engine.py:243-246: no
    # measurable volatility -> no evidence).  The two implementations must agree
    # at the ``n == 1`` boundary as well -- a ``NaN`` here would silently void
    # every gate that reads ``annualized_volatility`` while ``sharpe_ratio``
    # reports ``0.0`` for the same input.  Mirror the engine: ``0.0`` for
    # ``n < 2``.  For every ``n >= 2`` the expression is unchanged.
    ann_vol = returns.std() * np.sqrt(252) if len(returns) > 1 else 0.0
    sharpe = sharpe_ratio(returns.values)

    # Drawdown
    equity = (1 + returns).cumprod()
    rolling_max = equity.expanding().max()
    drawdown = (equity - rolling_max) / rolling_max.where(rolling_max > 0, 1.0)
    max_dd = drawdown.min()

    # Profit factor
    gross_profit = returns[returns > 0].sum()
    gross_loss = abs(returns[returns < 0].sum())
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

    # Walk-forward stability (simplified: compare first half vs second half).
    # The ratio only measures persistence when BOTH halves are profitable:
    # a negative in-sample Sharpe means the strategy is already broken, and a
    # negative out-of-sample Sharpe means the edge did not persist. Without
    # this guard the ratio is sign-sensitive and can exceed the gate threshold
    # when both halves are losing (e.g. Sharpe -18 / -14 => 0.76 => PASS), which
    # is the opposite of "stable". See test_walkforward_passes_with_both_halves_losing.
    mid = len(returns) // 2
    sharpe_first = sharpe_ratio(returns.iloc[:mid].values)
    sharpe_second = sharpe_ratio(returns.iloc[mid:].values)
    if sharpe_first <= 0 or sharpe_second <= 0:
        wf_stability = 0.0
    else:
        wf_stability = sharpe_second / sharpe_first

    # Parameter stability: the PROMPT_V2.md evidence gates require a
    # "performance stable within +/-1 standard deviation of optimal
    # parameters" check. Without a parameter grid here we proxy it with the
    # walk-forward fold Sharpes: the fraction of folds that remain
    # out-of-sample profitable (Sharpe > 0) measures how sensitive the
    # strategy is to which sub-sample is held out. A perfectly stable
    # strategy scores 1.0 (every fold profitable); a wildly unstable one
    # scores 0.0. Threshold 0.8 = >=80% of folds profitable.
    _wf_splits = walk_forward_splits(len(returns), n_splits=5)
    _fold_sharpes = [sharpe_ratio(returns.iloc[te].values) for _, te in _wf_splits if len(te) > 1]
    if len(_fold_sharpes) > 0:
        param_stability = float(np.mean(np.array(_fold_sharpes) > 0))
    else:
        param_stability = 0.0

    results = {
        "sharpe": sharpe,
        "sharpe_pass": sharpe >= thresholds["min_sharpe"],
        "n_trades": n_trades,
        "trades_pass": n_trades >= thresholds["min_trades"],
        "profit_factor": profit_factor,
        "profit_factor_pass": profit_factor >= thresholds["min_profit_factor"],
        "max_drawdown": max_dd,
        "drawdown_pass": max_dd >= -thresholds["max_drawdown"],
        "walkforward_stability": wf_stability,
        "walkforward_pass": wf_stability >= thresholds["min_walkforward_stability"],
        "param_stability": param_stability,
        "param_stability_pass": param_stability >= thresholds["min_param_stability"],
        "annualized_return": ann_return,
        "annualized_volatility": ann_vol,
        "total_return": total_return,
    }

    results["all_pass"] = all(
        [
            results["sharpe_pass"],
            results["trades_pass"],
            results["profit_factor_pass"],
            results["drawdown_pass"],
            results["walkforward_pass"],
            results["param_stability_pass"],
        ]
    )

    return results


_PURGED_CV_NOT_SUPPLIED: Any = object()


def _purged_cv_operands_valid(
    n_samples: Any,
    n_splits: Any,
    purge: Any,
    embargo: Any,
    n_test_splits: Any = _PURGED_CV_NOT_SUPPLIED,
) -> bool:
    """Whether the shared purged/CV operands are finite, non-negative integers.

    ``purged_kfold_splits`` and ``combinatorial_purged_cv`` share the same
    boundary arithmetic -- ``n_samples // n_splits`` for the fold size and
    ``mask[lo:hi]`` slices for the purge/embargo windows -- so they share the
    same guard. Both used to walk straight into that arithmetic on
    config-degenerate scalars:

    * a non-finite operand (the H58/H61/H62 input class -- an ``inf``, a
      ``-inf`` or a ``nan`` reaching a pure function that has no caller to
      filter for it) is not a sample count, a split count, a purge width or an
      embargo width. ``n_samples=nan`` makes ``np.arange(nan)`` raise
      ``ValueError: arange: cannot compute length``; ``purge=inf`` makes
      ``mask[lo:hi]`` with ``hi=inf`` raise ``IndexError``; ``embargo=inf``
      makes the same slice raise. All are crashes out of a function every
      caller treats as returning a list.
    * a non-integer operand (a ``float`` such as ``1.5``) is not a positional
      width either: ``mask[lo:hi]`` with a float slice index raises
      ``TypeError: slice indices must be integers or None or have an
      __index__ method``, and ``n_samples // n_splits`` with a float dividend
      returns a float that then feeds ``range()`` and raises ``TypeError:
      'float' object cannot be interpreted as an integer``.
    * a negative operand is a sign error in the caller's intent. A negative
      ``n_samples`` or ``n_splits`` is already rejected by the existing
      ``<= 0`` test, but a negative ``purge`` or ``embargo`` inverts the
      window (``lo = max(0, test_start - purge)`` with ``purge=-1`` yields
      ``lo = test_start + 1``, so the purge masks the *wrong* side and
      training data leaks across the test fold) -- a silent wrong answer
      rather than a rejection.
    * a ``n_samples`` beyond ``np.intp`` range (a huge Python ``int`` such
      as ``10**400``, reachable from a YAML integer or an env-override
      ``int()`` parse -- both arbitrary-precision -- passes the
      ``isinstance``/``>= 0`` screen, then ``np.ones(n_samples)`` raises
      ``ValueError: Maximum allowed size exceeded`` / ``array is too big``
      (reproduced first-hand at ``10**400`` and at ``2**63``). ``n_samples``
      is the only operand that drives an allocation or an index, so only
      it is size-screened: ``purge``/``embargo`` are clamped by
      ``min(n_samples, ...)`` and a huge ``embargo`` correctly masks the
      rest of the series today, so screening them would change valid
      behaviour. An un-indexable ``n_samples`` fails closed to ``[]``.

    * a ``n_test_splits=None`` (a YAML null forwarded through caller config)
      collided with this guard's old ``None`` default meaning "not supplied"
      (the ``purged_kfold_splits`` path): the operand was excluded from the
      screen, passed it, and raised ``TypeError`` at the
      ``n_test_splits >= n_splits`` comparison in ``combinatorial_purged_cv``
      (reproduced first-hand). "Not supplied" is now a private sentinel, so
      a caller-supplied ``None`` is screened like every other non-integer
      operand and fails closed to ``[]``; ``None`` was never a valid count
      here (it crashed), so no valid-domain behaviour changes.

    The valid domain keeps ``0`` for ``purge``/``embargo``/``n_test_splits``
    (the documented degenerate boundary: no purge, no embargo, and for the
    combinatorial scheme ``n_test_splits == 0`` is the empty-combination case
    the existing ``test_combinatorial_purged_cv_invalid`` pins) and ``1`` for
    ``n_splits`` (the smallest fold count that produces a window). A
    ``purge``/``embargo`` wider than the series is NOT degenerate here: it is
    the mechanism that leaves no admissible training set, and the existing
    contract (``test_purged_kfold_drops_a_fold_with_no_training_data``:
    ``purged_kfold_splits(4, n_splits=2, purge=10) == []``) requires the fold
    to be *dropped*, returning ``[]`` -- so those large-but-finite values
    pass through to the existing logic. For every input in the valid domain
    the arithmetic is bit-identical to before: this guard only short-circuits
    the degenerate cases. See tests/test_statistics.py.
    """
    operands = (n_samples, n_splits, purge, embargo)
    if n_test_splits is not _PURGED_CV_NOT_SUPPLIED:
        operands = operands + (n_test_splits,)
    if not all(
        isinstance(op, (int, np.integer)) and not isinstance(op, bool) and op >= 0
        for op in operands
    ):
        return False
    # ``n_samples`` screens above already established it is a non-negative
    # int; the comparison runs on the original operand, so in-range values
    # keep their original type in the arithmetic below and are bit-identical.
    return n_samples <= np.iinfo(np.intp).max


def purged_kfold_splits(
    n_samples: int,
    n_splits: int = 5,
    purge: int = 0,
    embargo: int = 0,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Generate purged k-fold train/test splits with optional embargo."""
    if not _purged_cv_operands_valid(n_samples, n_splits, purge, embargo):
        return []
    if n_samples == 0 or n_splits == 0:
        return []
    fold_size = n_samples // n_splits
    if fold_size == 0:
        return []
    splits = []
    for i in range(n_splits):
        test_start = i * fold_size
        test_end = n_samples if i == n_splits - 1 else (i + 1) * fold_size
        test_idx = np.arange(test_start, test_end)
        mask = np.ones(n_samples, dtype=bool)
        mask[test_start:test_end] = False
        lo = max(0, test_start - purge)
        hi = min(n_samples, test_end + purge)
        mask[lo:hi] = False
        emb_start = test_end
        emb_end = min(n_samples, test_end + embargo)
        mask[emb_start:emb_end] = False
        train_idx = np.where(mask)[0]
        if len(train_idx) > 0 and len(test_idx) > 0:
            splits.append((train_idx, test_idx))
    return splits


def combinatorial_purged_cv(
    n_samples: int,
    n_splits: int = 5,
    n_test_splits: int = 2,
    purge: int = 0,
    embargo: int = 0,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Generate combinatorial purged cross-validation splits."""
    if not _purged_cv_operands_valid(n_samples, n_splits, purge, embargo, n_test_splits):
        return []
    if n_samples == 0 or n_splits == 0 or n_test_splits == 0:
        return []
    if n_test_splits >= n_splits:
        return []
    fold_size = n_samples // n_splits
    if fold_size == 0:
        return []
    groups = []
    for i in range(n_splits):
        s = i * fold_size
        e = n_samples if i == n_splits - 1 else (i + 1) * fold_size
        groups.append((s, e))
    splits = []
    for test_groups in _combinations(range(n_splits), n_test_splits):
        test_idx = np.concatenate([np.arange(groups[g][0], groups[g][1]) for g in test_groups])
        mask = np.ones(n_samples, dtype=bool)
        for g in test_groups:
            s, e = groups[g]
            mask[s:e] = False
            lo = max(0, s - purge)
            hi = min(n_samples, e + purge)
            mask[lo:hi] = False
            emb_start = e
            emb_end = min(n_samples, e + embargo)
            mask[emb_start:emb_end] = False
        train_idx = np.where(mask)[0]
        if len(train_idx) > 0 and len(test_idx) > 0:
            splits.append((train_idx, test_idx))
    return splits
