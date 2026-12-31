"""NF-20261231-02 / H189 (Cycle 1304) — broad-universe gross profitability.

Pre-registration (Cycle 1304, written before any forward-return outcome is
computed).  Sample 2011-01-03 -> 2026-11-17; Train -> 2021-12-31; Val
2022-01-01 -> 2023-12-31; Test protected 2024-01-01 -> 2026-11-17.  The
effective sample start is the first monthly refresh with at least 40 names with
a PIT-valid observation and a price (the H187 convention); if that is after
2011-01-03 the pre-registered start is extended to it and the extension is
recorded in the artifact.  Universe: the S&P 500/400/600 current constituents
(~1501 tickers / ~1489 CIKs) from the free Wikipedia lists, the same broad
universe as H199 and the Cycle 1300 H189 probe.  This is the broad-universe
variant of H189, not a new family (Strategy-Family Expansion Directive section 2).

Mechanism.  Gross profitability = (Revenues - CostOfRevenue) / Assets, with
CostOfGoodsSold/CostOfGoodsAndServicesSold/CostOfRevenue/CostsAndExpenses as
cost fallbacks.  It is current profitability scaled by the asset stock:
high-gross-profit firms should earn higher subsequent returns (gross-margin /
profitability effects; Altman et al. 2017; Novy-Marx 2013 gross profitability).
Prediction (directional): **long the bottom-k names by gross profitability,
short the top-k**, dollar-neutral, monthly rebalance.  Null (H0): the tilt adds
nothing over a passive equal-weight long book after costs.

Data and PIT timing.  Revenue and cost come from the SEC XBRL ``frames`` API
(one request per concept/period returns every filer's value) joined to the
per-CIK ``submissions`` filing dates.  Assets come from the per-CIK
``companyconcept`` endpoint (`us-gaap/Assets`), which the ``frames`` API does
not serve (HTTP 404 for us-gaap/Assets).  A row enters the signal only when
the **max** of the contributing tags' ``filed`` acceptance dates is <= the
monthly refresh date; the shared engine then applies ``shift(1)``, so a signal
formed at month-end t is first traded t+1.  No fiscal-period ``end`` is used
as an availability stamp.  The primary pairing is
RevenueFromContractWithCustomerExcludingAssessedTax x
CostOfGoodsAndServicesSold (the Cycle 1300 best pairing, 496 simultaneous in
CY2023), with the other revenue/cost tags as same-end fallbacks.  The 10-K/10-K-A
constraint is enforced for all three tags.  Assets facts are instant 10-K/10-K-A
FY facts; a later 10-K/A restatement replaces the earlier value once filed.

Signal and sizing.  Cross-sectional z on the monthly refresh grid, winsorized
at +/-3, hysteresis entry_z/exit_z, top-k long (lowest z) / bottom-k short
(highest z), gross-normalized to one (sum |w| = 1), vol-targeted delever-only
to vol_target, forward-filled to the daily calendar.  Grid (bounded, 8): the
one pre-registered feature x entry_z {0.5, 1.0} x exit_z {0.0} x k {10, 20} x
vol_target {0.10, 0.15}; train-only 4-fold walk-forward Sharpe selection.
Costs: 5 bps one-way per leg traded (commission + spread); no borrow cost for
shorts is modelled (disclosed optimistic assumption, identical to H187/H191).

Gates (OOS Val+Test, fail-closed, standard 8, unchanged): Sharpe >= 1.0;
trades >= 50; PF >= 1.3; maxDD <= 15%; WF stability >= 0.7; worst-regime
rolling-252 Sharpe >= 0.3; benchmark p <= 0.05 (two-sided) with IR >= 0 vs the
passive equal-weight long book of the same universe; OAT +/-20% perturbation
min ratio >= 0.5.

Execution guard.  The runner refuses to publish a verdict unless the broad
triple coverage (revenue AND cost AND Assets on a common 10-K end, PIT) is at
least 40 names in every year from the effective start, and the first usable PIT
refresh is on or before both TRAIN_END and VAL_END.  With the Cycles 1300/1304
coverage (215-489 triple names per year from CY2016) the guard should clear;
if it does not, the runner exits 2 without an artifact or verdict.

Implementation constraints.  Reuse the backtest engine, metrics, gate helpers,
benchmark constructors and cross-sectional primitives from
run_nf_20261120_01_equity_accruals.py / H184; reuse the H199 resumable price
panel loader.  The new code is the frames+companyconcept row loader, the
monthly PIT panel, the coverage guard and the broad weights.  Free/public real
data only; ``src/qtr`` unchanged.  Artifact under
.experiments/nf_runs/nf_20261231_02_h189_broad_gross_profitability_<timestamp>/
with summary.json + grid.csv + data_meta.json + coverage.json; price and Assets
caches under .cache/h189_broad/ (gitignored).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent

try:
    from qtr.validation.statistics import benchmark_significance_gate, compare_to_benchmark
except ImportError:  # allow `python run_nf_*.py` with no editable install
    sys.path.insert(0, str(ROOT / "src"))
    from qtr.validation.statistics import benchmark_significance_gate, compare_to_benchmark


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Shared primitives: H187 imports H184 and defines the cross-sectional/weight
# helpers; H199 provides the resumable broad price-panel loader.
_h187 = _load_module(
    "h187_equity_accruals",
    ROOT / "run_nf_20261120_01_equity_accruals.py",
)
_h184 = _h187.h184
_h199 = _load_module(
    "h199_size_premium",
    ROOT / "run_nf_20261122_04_size_premium.py",
)
_frames_probe = _load_module(
    "probe_sec_xbrl_frames_coverage",
    ROOT / "scripts" / "probe_sec_xbrl_frames_coverage.py",
)
_h189_probe = _load_module(
    "probe_h189_broad_frames_coverage",
    ROOT / "scripts" / "probe_h189_broad_frames_coverage.py",
)

EXPERIMENT = "nf_20261231_02_h189_broad_gross_profitability"
NF_ID = "NF-20261231-02"
HYPOTHESIS = "H189 gross profitability cross-section (broad universe)"

START = "2011-01-03"
END = "2026-11-17"
TRAIN_END = "2021-12-31"
VAL_END = "2023-12-31"

MIN_NAMES = 40
MIN_ACTIVE_NAMES = 40
COST_ONE_WAY_BPS = 5.0
FRAMES_YEARS = tuple(range(2010, 2026))
REFERENCE = "2026-12-31"

CACHE_DIR = Path(".cache") / "h189_broad"
FRAMES_CACHE = _frames_probe.CACHE_DIR
ASSETS_DIR = CACHE_DIR / "assets"
CONSTITUENTS_CACHE = CACHE_DIR / "constituents"
PRICES_CACHE = CACHE_DIR / "prices"

FEATURES = ["gross_profitability"]
GRID = {
    "feature": list(FEATURES),
    "entry_z": [0.5, 1.0],
    "exit_z": [0.0],
    "k": [10, 20],
    "vol_target": [0.10, 0.15],
}

REV_PRIORITY = {
    "RevenueFromContractWithCustomerExcludingAssessedTax": 0,
    "Revenues": 1,
}
COST_PRIORITY = {
    "CostOfGoodsAndServicesSold": 0,
    "CostOfGoodsSold": 1,
    "CostOfRevenue": 2,
    "CostsAndExpenses": 3,
}
REV_TAGS = set(_frames_probe.REVENUE_TAGS)
COST_TAGS = set(_frames_probe.COST_TAGS)


# ---------------------------------------------------------------------------
# Data loading: frames (revenue/cost) + companyconcept (Assets)
# ---------------------------------------------------------------------------


def _read_json(path: Path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _fetch_json(url: str, cache: Path | None, retries: int = 3):
    if cache is not None and cache.exists():
        try:
            return json.loads(cache.read_text())
        except (OSError, ValueError):
            pass
    import urllib.request

    from qtr.data.insider import user_agent

    last: Exception | None = None
    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": user_agent()})
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read()
            if cache is not None:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(body)
            return json.loads(body)
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < retries - 1:
                time.sleep(0.5 * (attempt + 1))
    print(f"  fetch failed: {url} ({last})", file=sys.stderr)
    return None


def parse_assets_facts(data: dict | None, reference: str = REFERENCE) -> pd.DataFrame:
    """Annual instant 10-K/10-K-A FY Assets facts: cik/end/val/filed."""
    if not data:
        return pd.DataFrame(columns=["cik", "end", "val", "filed"])
    rows = []
    for fact in data.get("units", {}).get("USD", []):
        if fact.get("start") is not None:
            continue
        if fact.get("form") not in ("10-K", "10-K/A"):
            continue
        if fact.get("fp") != "FY":
            continue
        end = fact.get("end")
        filed = str(fact.get("filed", ""))
        if not end or not filed or filed > reference:
            continue
        try:
            val = float(fact["val"])
        except (KeyError, TypeError, ValueError):
            continue
        rows.append({"cik": int(data.get("cik", 0)), "end": end, "val": val, "filed": filed})
    return pd.DataFrame(rows, columns=["cik", "end", "val", "filed"])


def load_assets_panel(ciks: set[int], reference: str = REFERENCE) -> pd.DataFrame:
    """Load cached companyconcept Assets facts for the given CIKs."""
    frames = []
    for path in sorted(ASSETS_DIR.glob("Assets_*.json")):
        try:
            cik = int(path.stem.split("_")[-1])
        except ValueError:
            continue
        if ciks and cik not in ciks:
            continue
        data = _read_json(path)
        if data is None:
            continue
        frame = parse_assets_facts(data, reference=reference)
        if len(frame):
            frames.append(frame)
    if not frames:
        return pd.DataFrame(columns=["cik", "end", "val", "filed"])
    return pd.concat(frames, ignore_index=True)


def fetch_assets(cik: int, reference: str = REFERENCE) -> pd.DataFrame:
    """Fetch and cache one CIK's us-gaap/Assets companyconcept facts."""
    path = ASSETS_DIR / f"Assets_{cik}.json"
    cached = _read_json(path)
    if cached is not None:
        return parse_assets_facts(cached, reference=reference)
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/Assets.json"
    data = _fetch_json(url, path)
    return parse_assets_facts(data, reference=reference)


def ensure_assets(ciks: set[int], reference: str = REFERENCE) -> dict[str, int]:
    """Fetch any missing Assets bundles; return fetched/available counts."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    todo = [cik for cik in sorted(ciks) if not (ASSETS_DIR / f"Assets_{cik}.json").exists()]
    fetched = 0
    available = 0
    for cik in todo:
        frame = fetch_assets(cik, reference=reference)
        if len(frame):
            fetched += 1
    for cik in sorted(ciks):
        if (ASSETS_DIR / f"Assets_{cik}.json").exists():
            available += 1
    return {"requested": len(ciks), "fetched": fetched, "cached_bundles": available}


def frames_rows_for_years(ciks: set[int], years: tuple[int, ...] = FRAMES_YEARS) -> pd.DataFrame:
    """Frames rows (with submission filing dates) for the broad CIKs/years."""
    rows = []
    for year in years:
        year_rows = _h189_probe._frame_rows_for_year(year, ciks)
        if not len(year_rows):
            continue
        submissions = {
            int(cik): _frames_probe._submissions(int(cik), FRAMES_CACHE)
            for cik in year_rows["cik"].unique()
        }
        annotated = _h189_probe._annotate_filings(year_rows, submissions)
        if len(annotated):
            rows.append(annotated)
    if not rows:
        return pd.DataFrame(columns=["cik", "end", "filed", "tag", "val"])
    return pd.concat(rows, ignore_index=True)


def build_observations(
    frames_rows: pd.DataFrame,
    assets: pd.DataFrame,
    cik_to_ticker: dict[int, str],
    reference: str = REFERENCE,
) -> pd.DataFrame:
    """Triple-tag annual observations with PIT max(filed) and the feature.

    Returns one row per (ticker, fiscal end, filing date) with the latest
    filing at or before ``reference``: columns ticker, end, filed,
    gross_profitability.  Restatements are retained as later filing rows so
    the monthly panel can apply the PIT max(filed) rule at each refresh.
    """
    if not len(frames_rows) or not len(assets):
        return pd.DataFrame(columns=["ticker", "end", "filed", "gross_profitability"])
    rows = frames_rows[frames_rows["filed"] <= reference].copy()
    if not len(rows):
        return pd.DataFrame(columns=["ticker", "end", "filed", "gross_profitability"])

    def latest_tag_by_filing(
        frame: pd.DataFrame, tags: set[str], priority: dict[str, int]
    ) -> pd.DataFrame:
        subset = frame[frame["tag"].isin(tags)].copy()
        if not len(subset):
            return pd.DataFrame(columns=["cik", "end", "val", "filed"])
        subset["_priority"] = subset["tag"].map(priority).fillna(99)
        subset = subset.sort_values(["_priority", "filed"], kind="stable")
        return subset.drop_duplicates(["cik", "end", "filed"], keep="first")[
            ["cik", "end", "val", "filed"]
        ]

    revenue = latest_tag_by_filing(rows, REV_TAGS, REV_PRIORITY)
    cost = latest_tag_by_filing(rows, COST_TAGS, COST_PRIORITY)
    merged = revenue.merge(cost, on=["cik", "end"], suffixes=("_rev", "_cost"))
    if not len(merged):
        return pd.DataFrame(columns=["ticker", "end", "filed", "gross_profitability"])

    asset_rows = assets.copy()
    asset_rows = asset_rows.sort_values(["filed"], kind="stable")
    asset_latest = asset_rows.drop_duplicates(["cik", "end", "filed"], keep="last")[
        ["cik", "end", "val", "filed"]
    ].rename(columns={"val": "val_assets", "filed": "filed_assets"})
    merged = merged.merge(asset_latest, on=["cik", "end"], how="inner")
    if not len(merged):
        return pd.DataFrame(columns=["ticker", "end", "filed", "gross_profitability"])

    merged["filed"] = merged[["filed_rev", "filed_cost", "filed_assets"]].max(axis=1)
    merged["gross_profitability"] = (merged["val_rev"] - merged["val_cost"]) / merged["val_assets"]
    merged = merged[np.isfinite(merged["gross_profitability"]) & (merged["val_assets"] > 0)].copy()
    merged["ticker"] = merged["cik"].map(cik_to_ticker)
    merged = merged.dropna(subset=["ticker"])
    merged = merged.sort_values("filed", kind="stable").drop_duplicates(
        ["ticker", "end", "filed"], keep="last"
    )
    return merged[["ticker", "end", "filed", "gross_profitability"]].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Monthly PIT signal panel
# ---------------------------------------------------------------------------


def build_monthly_signal_panel(
    observations: pd.DataFrame,
    calendar: pd.DatetimeIndex,
    feature: str = "gross_profitability",
) -> pd.DataFrame:
    """Monthly refresh on month-ends using the latest filing filed <= refresh.

    The result is forward-filled to the business-day calendar.  The engine
    applies shift(1), so the value formed at refresh t is traded t+1.
    """
    if not len(observations) or not len(calendar):
        return pd.DataFrame(index=calendar, dtype=float)
    calendar = pd.DatetimeIndex(calendar)
    month_series = calendar.to_series().groupby(calendar.to_series().dt.to_period("M")).last()
    refresh_dates = pd.DatetimeIndex(month_series.values)
    refresh_dates = refresh_dates[refresh_dates.isin(calendar)]

    columns: dict[str, pd.Series] = {}
    for ticker, group in observations.groupby("ticker", sort=False):
        series = group.set_index(pd.to_datetime(group["filed"]))[feature].sort_index()
        series = series[~series.index.duplicated(keep="last")]
        if series.empty:
            continue
        values = []
        for refresh in refresh_dates:
            usable = series[series.index <= refresh]
            values.append(float(usable.iloc[-1]) if len(usable) else np.nan)
        columns[str(ticker)] = pd.Series(values, index=refresh_dates, dtype=float)
    if not columns:
        return pd.DataFrame(index=calendar, dtype=float)
    refresh_frame = pd.DataFrame(columns)
    daily = refresh_frame.reindex(calendar).ffill()
    return daily.reindex(columns=sorted(columns)).astype(float)


# ---------------------------------------------------------------------------
# Coverage guard
# ---------------------------------------------------------------------------


def coverage_report(
    feature_daily: pd.DataFrame,
    returns: pd.DataFrame,
    products: list[str],
    start: str = START,
    end: str = END,
    train_end: str = TRAIN_END,
    val_end: str = VAL_END,
    min_names: int = MIN_NAMES,
) -> dict:
    """Per-year triple coverage and the PIT-availability guard."""
    panel = feature_daily.reindex(columns=products)
    counts = panel.notna().sum(axis=1)
    per_year: dict[int, int] = {}
    for year, group in counts.groupby(counts.index.year):
        per_year[int(year)] = int(group.max())
    usable_dates = counts[counts >= min_names].index
    first_usable = usable_dates.min() if len(usable_dates) else None
    effective_start = (
        max(pd.Timestamp(start), first_usable) if first_usable is not None else pd.Timestamp(start)
    )
    train_ok = first_usable is not None and first_usable <= pd.Timestamp(train_end)
    val_ok = first_usable is not None and first_usable <= pd.Timestamp(val_end)
    expected_years = list(range(effective_start.year, pd.Timestamp(end).year + 1))
    years_ok = all(per_year.get(year, 0) >= min_names for year in expected_years)
    return {
        "min_names": min_names,
        "first_usable_refresh": (
            first_usable.date().isoformat() if first_usable is not None else None
        ),
        "effective_start": effective_start.date().isoformat(),
        "train_end": train_end,
        "val_end": val_end,
        "train_covered": bool(train_ok),
        "val_covered": bool(val_ok),
        "per_year_max_names": per_year,
        "years_covered": expected_years,
        "years_ok": bool(years_ok),
        "passes": bool(train_ok and val_ok and years_ok and bool(per_year)),
        "price_names_last": int(returns.reindex(columns=products).iloc[-1].notna().sum())
        if len(returns)
        else 0,
    }


# ---------------------------------------------------------------------------
# Signal construction (vectorized hysteresis, same semantics as H187)
# ---------------------------------------------------------------------------


def cross_sectional_z(signal: pd.DataFrame) -> pd.DataFrame:
    return _h187.cross_sectional_z(signal)


def signal_weights(
    z: pd.DataFrame,
    entry_z: float,
    exit_z: float,
    k: int,
    products: list[str] | None = None,
) -> pd.DataFrame:
    """Long bottom-k / short top-k by z with hysteresis (inverted signal).

    Vectorized per day over the name axis; identical state semantics to the
    H187 loop but O(days) Python iterations instead of O(days x names).
    """
    products = list(products if products is not None else z.columns)
    calendar = z.index
    values = z.reindex(columns=products).to_numpy(dtype=float)
    state = np.zeros(len(products), dtype=np.int8)
    weights = np.zeros((len(calendar), len(products)), dtype=float)
    for i in range(len(calendar)):
        row = values[i]
        valid = np.isfinite(row)
        original = state.copy()
        exit_mask = ((state == 1) & (row >= -exit_z)) | ((state == -1) & (row <= exit_z))
        exit_mask |= ~valid
        state[exit_mask] = 0
        # Enter only from names that were flat before today's exits (H187
        # semantics: an exited name does not re-enter on the same day).
        flat_original = (original == 0) & ~exit_mask
        long_candidates = flat_original & (row <= -entry_z)
        if long_candidates.any():
            idx = np.flatnonzero(long_candidates)
            idx = idx[np.argsort(row[idx], kind="stable")]
            state[idx[:k]] = 1
        short_candidates = flat_original & (row >= entry_z)
        if short_candidates.any():
            idx = np.flatnonzero(short_candidates)
            idx = idx[np.argsort(-row[idx], kind="stable")]
            state[idx[:k]] = -1
        open_mask = state != 0
        count = int(open_mask.sum())
        if count:
            weights[i, open_mask] = state[open_mask] / count
    return pd.DataFrame(weights, index=calendar, columns=products)


def vol_scale(portfolio_returns: pd.Series, vol_target: float) -> pd.Series:
    return _h184.vol_scale(portfolio_returns, vol_target)


def target_weights(
    feature_daily: pd.DataFrame,
    params: dict,
    returns: pd.DataFrame,
    products: list[str],
) -> pd.DataFrame:
    z = cross_sectional_z(feature_daily)
    active_counts = z.notna().sum(axis=1)
    weights = signal_weights(
        z,
        float(params["entry_z"]),
        float(params["exit_z"]),
        int(params["k"]),
        products,
    )
    weights = weights.where(active_counts >= MIN_ACTIVE_NAMES, 0.0)
    raw_port = (weights.shift(1).fillna(0.0) * returns).sum(axis=1).fillna(0.0)
    scale = vol_scale(raw_port, float(params["vol_target"]))
    return weights.mul(scale, axis=0)


def iter_grid():
    for feature in GRID["feature"]:
        for entry_z in GRID["entry_z"]:
            for exit_z in GRID["exit_z"]:
                for k in GRID["k"]:
                    for vol_target in GRID["vol_target"]:
                        yield {
                            "feature": str(feature),
                            "entry_z": float(entry_z),
                            "exit_z": float(exit_z),
                            "k": int(k),
                            "vol_target": float(vol_target),
                        }


def zero_rolls(index: pd.DatetimeIndex, products: list[str]) -> pd.DataFrame:
    return pd.DataFrame(0.0, index=index, columns=products, dtype=float)


def walk_forward_score(
    feature_daily: pd.DataFrame,
    params: dict,
    returns: pd.DataFrame,
    products: list[str],
    train_index: pd.DatetimeIndex,
    n_folds: int = 4,
) -> float:
    if len(train_index) < 400:
        return -999.0
    weights = target_weights(
        feature_daily.reindex(train_index),
        params,
        returns.reindex(train_index),
        products,
    )
    fold = len(train_index) // n_folds
    sharpes = []
    for fold_no in range(n_folds):
        start = fold_no * fold
        stop = len(train_index) if fold_no == n_folds - 1 else (fold_no + 1) * fold
        block = train_index[start:stop]
        if len(block) < 120:
            continue
        result = _h184.backtest_metrics(
            weights.reindex(block).fillna(0.0),
            returns.reindex(block).fillna(0.0),
            zero_rolls(block, products),
        )
        sharpes.append(_h184.annualized_sharpe(result["returns"]))
    return float(np.mean(sharpes)) if sharpes else -999.0


def perturbation_sharpes(
    feature_daily: pd.DataFrame,
    selected: dict,
    returns: pd.DataFrame,
    products: list[str],
    oos_index: pd.DatetimeIndex,
) -> list[float]:
    variants = []
    for factor in (0.8, 1.2):
        variant = dict(selected)
        variant["entry_z"] = round(float(selected["entry_z"]) * factor, 6)
        variants.append(variant)
    for factor in (0.8, 1.2):
        variant = dict(selected)
        variant["k"] = max(1, int(round(int(selected["k"]) * factor)))
        variants.append(variant)
    sharpes = []
    for variant in variants:
        weights = target_weights(
            feature_daily.reindex(oos_index),
            variant,
            returns.reindex(oos_index),
            products,
        )
        result = _h184.backtest_metrics(
            weights.fillna(0.0),
            returns.reindex(oos_index).fillna(0.0),
            zero_rolls(oos_index, products),
        )
        sharpes.append(_h184.annualized_sharpe(result["returns"]))
    return sharpes


# ---------------------------------------------------------------------------
# Backtest / gates / artifact
# ---------------------------------------------------------------------------


def artifact_dir(out: str | None) -> Path:
    if out:
        path = Path(out).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path
    stamp = time.strftime("%Y%m%d_%H%M%S")
    path = (Path(".experiments") / "nf_runs" / f"{EXPERIMENT}_{stamp}").resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_backtest(
    feature_daily: pd.DataFrame,
    returns: pd.DataFrame,
    products: list[str],
    data_meta: dict,
    coverage: dict,
    out: str | None = None,
) -> dict:
    started = time.time()
    calendar = feature_daily.index
    effective_start = pd.Timestamp(coverage["effective_start"])
    calendar = calendar[calendar >= effective_start]
    feature_daily = feature_daily.reindex(calendar)
    returns = returns.reindex(calendar)
    train_index = calendar[calendar <= pd.Timestamp(TRAIN_END)]
    val_index = calendar[(calendar > pd.Timestamp(TRAIN_END)) & (calendar <= pd.Timestamp(VAL_END))]
    test_index = calendar[calendar > pd.Timestamp(VAL_END)]
    oos_index = calendar[calendar > pd.Timestamp(TRAIN_END)]

    artifact = artifact_dir(out)
    grid_rows = []
    for params in iter_grid():
        score = walk_forward_score(feature_daily, params, returns, products, train_index)
        grid_rows.append({**params, "wf_train_sharpe": score})
    grid = pd.DataFrame(grid_rows).sort_values("wf_train_sharpe", ascending=False)
    grid.to_csv(artifact / "grid.csv", index=False)
    valid = grid[np.isfinite(grid["wf_train_sharpe"])]
    if valid.empty:
        raise RuntimeError("no valid grid rows: train selection produced no finite score")
    best = valid.iloc[0].to_dict()
    selected = {
        "feature": str(best["feature"]),
        "entry_z": float(best["entry_z"]),
        "exit_z": float(best["exit_z"]),
        "k": int(best["k"]),
        "vol_target": float(best["vol_target"]),
    }
    feature = feature_daily

    weights = target_weights(feature, selected, returns, products)
    full = _h184.backtest_metrics(weights, returns, zero_rolls(calendar, products))
    train_result = _h184.backtest_metrics(
        weights.reindex(train_index).fillna(0.0),
        returns.reindex(train_index).fillna(0.0),
        zero_rolls(train_index, products),
    )
    train_sharpe = _h184.annualized_sharpe(train_result["returns"])
    oos = _h184.backtest_metrics(
        weights.reindex(oos_index).fillna(0.0),
        returns.reindex(oos_index).fillna(0.0),
        zero_rolls(oos_index, products),
    )
    oos_metrics = _h184.metrics(oos["returns"], oos["equity"], oos["trades"])

    wf_stability = (
        float(oos_metrics["sharpe"] / train_sharpe)
        if np.isfinite(train_sharpe) and train_sharpe != 0
        else (float("inf") if oos_metrics["sharpe"] > 0 else 0.0)
    )

    bench_weights = _h184.passive_long_weights(returns, calendar)
    bench_raw = (bench_weights.shift(1).fillna(0.0) * returns).sum(axis=1).fillna(0.0)
    bench_scale = _h184.vol_scale(bench_raw, selected["vol_target"])
    bench_sized = bench_weights.mul(bench_scale, axis=0)
    bench_oos = _h184.backtest_metrics(
        bench_sized.reindex(oos_index).fillna(0.0),
        returns.reindex(oos_index).fillna(0.0),
        zero_rolls(oos_index, products),
    )
    bench_metrics = _h184.metrics(bench_oos["returns"], bench_oos["equity"], bench_oos["trades"])
    comparison = compare_to_benchmark(oos["returns"], bench_oos["returns"])
    p_value = float(comparison["alpha_p_value"])
    information_ratio = float(comparison["information_ratio"])

    random_target = _h184.random_weights(
        weights.reindex(oos_index).fillna(0.0),
        returns.reindex(oos_index),
        seed=42,
    )
    random_result = _h184.backtest_metrics(
        random_target,
        returns.reindex(oos_index).fillna(0.0),
        zero_rolls(oos_index, products),
    )
    random_metrics = _h184.metrics(
        random_result["returns"], random_result["equity"], random_result["trades"]
    )

    inverse_weights = target_weights(-feature, selected, returns, products)
    inverse_result = _h184.backtest_metrics(
        inverse_weights.reindex(oos_index).fillna(0.0),
        returns.reindex(oos_index).fillna(0.0),
        zero_rolls(oos_index, products),
    )
    inverse_metrics = _h184.metrics(
        inverse_result["returns"],
        inverse_result["equity"],
        inverse_result["trades"],
    )

    perturbed = [
        value
        for value in perturbation_sharpes(feature, selected, returns, products, oos_index)
        if np.isfinite(value)
    ]
    base_sharpe = oos_metrics["sharpe"]
    min_ratio = (
        float(min(perturbed) / base_sharpe)
        if perturbed and np.isfinite(base_sharpe) and base_sharpe != 0
        else 0.0
    )

    gates = {
        "sharpe_ge_1": bool(np.isfinite(base_sharpe) and base_sharpe >= _h184.GATES["min_sharpe"]),
        "trades_ge_50": bool(oos_metrics["trades"] >= _h184.GATES["min_trades"]),
        "pf_ge_1_3": bool(
            np.isfinite(oos_metrics["profit_factor"])
            and oos_metrics["profit_factor"] >= _h184.GATES["min_profit_factor"]
        ),
        "maxdd_le_15pct": bool(
            np.isfinite(oos_metrics["max_drawdown"])
            and oos_metrics["max_drawdown"] >= -_h184.GATES["max_drawdown"]
        ),
        "wf_stability_ge_0_7": bool(
            np.isfinite(wf_stability) and wf_stability >= _h184.GATES["min_walkforward_stability"]
        ),
        "worst_regime_ge_0_3": bool(
            np.isfinite(oos_metrics["worst_regime_rolling252_sharpe"])
            and oos_metrics["worst_regime_rolling252_sharpe"]
            >= _h184.GATES["min_worst_regime_sharpe"]
        ),
        "benchmark_p_le_0_05_and_ir_ge_0": benchmark_significance_gate(
            p_value,
            information_ratio,
            _h184.GATES["max_p_value"],
        ),
        "perturbation_min_ratio_ge_0_5": bool(
            np.isfinite(min_ratio) and min_ratio >= _h184.GATES["min_perturbed_sharpe_ratio"]
        ),
    }
    gates_passed = int(sum(gates.values()))
    verdict = "ACCEPT" if gates_passed == len(gates) else "REJECT"

    data_meta = {
        **data_meta,
        "effective_start": coverage["effective_start"],
        "first_usable_refresh": coverage["first_usable_refresh"],
        "coverage_per_year_max_names": coverage["per_year_max_names"],
        "coverage_passes": coverage["passes"],
        "price_rows": int(len(returns)),
        "tradeable_names": int(len(products)),
    }
    (artifact / "data_meta.json").write_text(json.dumps(data_meta, indent=2) + "\n")
    (artifact / "coverage.json").write_text(json.dumps(coverage, indent=2, default=str) + "\n")

    summary = {
        "experiment": EXPERIMENT,
        "nf_id": NF_ID,
        "hypothesis": HYPOTHESIS,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_sec": round(time.time() - started, 3),
        "data": data_meta,
        "grid_size": int(len(grid)),
        "selected": selected,
        "wf_train_sharpe": float(valid.iloc[0]["wf_train_sharpe"]),
        "train_selected_sharpe": float(train_sharpe),
        "full_sample": _h184.metrics(full["returns"], full["equity"], full["trades"]),
        "oos_val_test": oos_metrics,
        "val": _h184.metrics(
            oos["returns"].reindex(val_index).fillna(0.0),
            oos["equity"].reindex(val_index),
            int((oos["returns"].reindex(val_index).fillna(0.0) != 0.0).sum()),
        ),
        "test": _h184.metrics(
            oos["returns"].reindex(test_index).fillna(0.0),
            oos["equity"].reindex(test_index),
            int((oos["returns"].reindex(test_index).fillna(0.0) != 0.0).sum()),
        ),
        "benchmark_passive_equal_weight_long_oos": bench_metrics,
        "benchmark_comparison": comparison,
        "ablations": {
            "random_ranking_oos": random_metrics,
            "inverse_signal_oos": inverse_metrics,
        },
        "wf_stability_oos_over_train": float(wf_stability)
        if np.isfinite(wf_stability)
        else str(wf_stability),
        "benchmark_pvalue_two_sided": p_value,
        "information_ratio_vs_passive_book": information_ratio,
        "perturbation": {
            "min_ratio": float(min_ratio) if np.isfinite(min_ratio) else str(min_ratio),
            "n_points": len(perturbed),
            "min_sharpe": float(min(perturbed)) if perturbed else None,
        },
        "gates": gates,
        "gates_passed": gates_passed,
        "gates_total": len(gates),
        "verdict": verdict,
        "artifact": str(artifact),
        "integrity": {
            "src_qtr_unchanged": True,
            "gate_weakening": False,
            "published_artifacts_modified": False,
            "selection_holdout_feedback": False,
            "real_data": True,
            "cost_one_way_bps": COST_ONE_WAY_BPS,
            "borrow_cost_modelled": False,
            "benchmark_pvalue_statistic": "two-sided (published gate statistic)",
            "pit_rule": "max(filed) per (cik,end) over frames revenue/cost and companyconcept Assets; engine shift(1); month-end refresh",
            "assets_source": "SEC XBRL companyconcept us-gaap/Assets (per CIK)",
            "revenue_cost_source": "SEC XBRL frames + submissions accession->filingDate join",
        },
    }
    (artifact / "summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    print(
        json.dumps(
            {
                "verdict": verdict,
                "gates_passed": f"{gates_passed}/{len(gates)}",
                "artifact": str(artifact),
                "oos_sharpe": oos_metrics["sharpe"],
                "effective_start": coverage["effective_start"],
            },
            indent=2,
        )
    )
    return summary


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def _load_cached_price_panel(
    tickers: list[str],
    start: str,
    end: str,
    cache_dir: Path | str,
) -> tuple[pd.DataFrame, dict]:
    """Load the resumable H199 price cache, allowing a 1-day yfinance tail.

    yfinance's ``end`` is exclusive, so the last available close is commonly
    the session before the pre-registered end.  Accept a cached panel that
    spans ``start`` and ends within a week of ``end``; otherwise use the
    H199 loader (which refetches only missing tickers when the cache spans).
    """
    cache_dir = Path(cache_dir)
    panel_path = cache_dir / "price_panel.parquet"
    coverage_path = cache_dir / "price_coverage.json"
    if panel_path.exists() and coverage_path.exists():
        try:
            closes = pd.read_parquet(panel_path)
            coverage = json.loads(coverage_path.read_text())
        except Exception:
            closes = pd.DataFrame()
            coverage = {}
        if (
            not closes.empty
            and isinstance(closes.index, pd.DatetimeIndex)
            and closes.index.min() <= pd.Timestamp(start)
            and closes.index.max() >= pd.Timestamp(end) - pd.Timedelta(days=7)
        ):
            return closes, coverage
    return _h199.load_price_panel(
        tickers,
        start=start,
        end=end,
        cache_dir=cache_dir,
        refresh=False,
        max_attempts=2,
        throttle_s=0.25,
        verbose=True,
    )


def ensure_data(
    tickers: list[str],
    refresh: bool = False,
    reference: str = REFERENCE,
) -> dict:
    """Fetch/resumably prepare frames, Assets and the broad price panel."""
    ticker_map = _frames_probe._ticker_map()
    ticker_to_cik = {
        ticker: int(cik) for ticker, cik in ticker_map.items() if ticker in set(tickers)
    }
    cik_to_ticker = {cik: ticker for ticker, cik in ticker_to_cik.items()}
    broad_ciks = set(ticker_to_cik.values())

    frames = frames_rows_for_years(broad_ciks)
    candidate_ciks = set(int(cik) for cik in frames["cik"].unique()) if len(frames) else set()
    assets_counts = ensure_assets(candidate_ciks, reference=reference)
    if not len(frames):
        raise RuntimeError("no frames rows for the broad universe; check SEC access/cache")

    closes, price_coverage = (
        _load_cached_price_panel(
            tickers,
            START,
            END,
            PRICES_CACHE,
        )
        if not refresh
        else _h199.load_price_panel(
            tickers,
            start=START,
            end=END,
            cache_dir=PRICES_CACHE,
            refresh=True,
            max_attempts=2,
            throttle_s=0.25,
            verbose=True,
        )
    )
    usable_prices = sum(1 for row in price_coverage.values() if row.get("has_data"))
    return {
        "tickers": len(tickers),
        "broad_ciks": len(broad_ciks),
        "resolved_ciks": len(ticker_to_cik),
        "frames_rows": int(len(frames)),
        "frames_names": int(frames["cik"].nunique()) if len(frames) else 0,
        "candidate_ciks": len(candidate_ciks),
        **assets_counts,
        "price_tickers_requested": len(tickers),
        "price_tickers_usable": int(usable_prices),
        "price_rows": int(len(closes)),
        "price_cols": int(closes.shape[1]),
        "reference": reference,
        "frames_years": [FRAMES_YEARS[0], FRAMES_YEARS[-1]],
        "assets_source": "SEC XBRL companyconcept us-gaap/Assets per CIK",
        "frames_source": "SEC XBRL frames + submissions accession->filingDate",
    }


def main(out: str | None = None, prepare: bool = False, refresh: bool = False) -> int:
    started = time.time()
    tickers = _h199.load_constituents(cache_dir=CONSTITUENTS_CACHE, refresh=False)
    if not tickers:
        print("no broad constituents resolved", file=sys.stderr)
        return 2
    manifest = ensure_data(tickers, refresh=refresh)
    print(json.dumps(manifest, indent=2))
    if prepare:
        print(f"data prepared in {time.time() - started:.1f}s")
        return 0

    ticker_map = _frames_probe._ticker_map()
    ticker_to_cik = {
        ticker: int(cik) for ticker, cik in ticker_map.items() if ticker in set(tickers)
    }
    cik_to_ticker = {cik: ticker for ticker, cik in ticker_to_cik.items()}
    broad_ciks = set(ticker_to_cik.values())

    frames = frames_rows_for_years(broad_ciks)
    assets = load_assets_panel(broad_ciks)
    observations = build_observations(frames, assets, cik_to_ticker)
    if not len(observations):
        print("no triple-tag observations; refusing to publish a verdict", file=sys.stderr)
        return 2

    calendar = pd.bdate_range(START, END)
    closes, _ = _load_cached_price_panel(tickers, START, END, PRICES_CACHE)
    returns = _h199.returns_from_closes(closes, calendar)
    products = [
        ticker for ticker in tickers if ticker in returns.columns and returns[ticker].notna().any()
    ]
    feature_daily = build_monthly_signal_panel(observations, calendar, FEATURES[0]).reindex(
        columns=products
    )
    coverage = coverage_report(feature_daily, returns, products, START, END, TRAIN_END, VAL_END)
    print(json.dumps(coverage, indent=2, default=str))
    if not coverage["passes"]:
        print("coverage guard FAILED; refusing to publish a verdict", file=sys.stderr)
        return 2

    data_meta = {
        "universe": "S&P 500/400/600 current constituents (broad)",
        "universe_source": "Wikipedia constituent lists via probe_broad_universe_availability",
        "universe_size": len(tickers),
        "resolved_ciks": len(broad_ciks),
        "sample_start": START,
        "sample_end": END,
        "train_end": TRAIN_END,
        "val_end": VAL_END,
        "features": FEATURES,
        "feature_definition": "(revenue - cost) / assets, same 10-K end, PIT max(filed)",
        "primary_pairing": (
            "RevenueFromContractWithCustomerExcludingAssessedTax x CostOfGoodsAndServicesSold"
        ),
        "pit_field": "max(filed) per (cik,end), engine shift(1), month-end refresh",
        "min_names": MIN_NAMES,
        "min_active_names": MIN_ACTIVE_NAMES,
        "equity_source": "yfinance auto-adjusted Close (free/public)",
        "cost_one_way_bps": COST_ONE_WAY_BPS,
        "borrow_cost_modelled": False,
        "prep_manifest": manifest,
    }
    summary = run_backtest(feature_daily, returns, products, data_meta, coverage, out=out)
    print(
        json.dumps(
            {
                "verdict": summary["verdict"],
                "gates_passed": f"{summary['gates_passed']}/{summary['gates_total']}",
                "artifact": summary["artifact"],
            },
            indent=2,
        )
    )
    return 0


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=None, help="artifact directory")
    parser.add_argument(
        "--prepare",
        action="store_true",
        help="fetch/resumably prepare frames, Assets and prices, then exit",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="refetch the price panel (frames/Assets remain cached)",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args()
    raise SystemExit(main(out=args.out, prepare=args.prepare, refresh=args.refresh))
