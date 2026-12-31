import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "run_nf_20261231_02_h189_broad_gross_profitability.py"


def _load_runner():
    import importlib.util

    spec = importlib.util.spec_from_file_location("h189_runner_under_test", RUNNER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["h189_runner_under_test"] = module
    spec.loader.exec_module(module)
    return module


def test_runner_importable_and_help():
    assert RUNNER.exists()
    result = subprocess.run(
        [sys.executable, "-W", "error", str(RUNNER), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "--prepare" in result.stdout


def test_build_observations_prefers_primary_pair_and_keeps_restatements():
    module = _load_runner()
    frames = pd.DataFrame(
        [
            {
                "cik": 1,
                "end": "2020-12-31",
                "filed": "2021-03-01",
                "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
                "val": 100.0,
            },
            {
                "cik": 1,
                "end": "2020-12-31",
                "filed": "2021-03-01",
                "tag": "Revenues",
                "val": 90.0,
            },
            {
                "cik": 1,
                "end": "2020-12-31",
                "filed": "2021-03-01",
                "tag": "CostOfGoodsAndServicesSold",
                "val": 40.0,
            },
            {
                "cik": 2,
                "end": "2020-12-31",
                "filed": "2021-03-01",
                "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
                "val": 50.0,
            },
            {
                "cik": 2,
                "end": "2020-12-31",
                "filed": "2021-03-01",
                "tag": "CostOfGoodsSold",
                "val": 20.0,
            },
        ]
    )
    assets = pd.DataFrame(
        [
            {"cik": 1, "end": "2020-12-31", "val": 200.0, "filed": "2021-03-01"},
            {"cik": 1, "end": "2020-12-31", "val": 250.0, "filed": "2021-04-01"},
        ]
    )
    observations = module.build_observations(frames, assets, {1: "AAA", 2: "BBB"})
    # CIK 2 has no Assets and is excluded; CIK 1 keeps both filings of the
    # same fiscal end so the panel can apply PIT max(filed).
    assert list(observations["ticker"]) == ["AAA", "AAA"]
    assert abs(observations.loc[0, "gross_profitability"] - 0.30) < 1e-12
    assert abs(observations.loc[1, "gross_profitability"] - 0.24) < 1e-12
    assert observations.loc[0, "filed"] == "2021-03-01"
    assert observations.loc[1, "filed"] == "2021-04-01"


def test_build_monthly_signal_panel_applies_pit_max_filed():
    module = _load_runner()
    observations = pd.DataFrame(
        {
            "ticker": ["AAA", "AAA"],
            "end": ["2020-12-31", "2020-12-31"],
            "filed": ["2021-03-01", "2021-04-01"],
            "gross_profitability": [0.30, 0.24],
        }
    )
    calendar = pd.bdate_range("2021-01-01", "2021-06-30")
    panel = module.build_monthly_signal_panel(observations, calendar)
    # The 2021-04-01 restatement is not usable before its filing date; the
    # 2021-04-30 refresh is the first month-end that can use it.
    assert panel.loc["2021-03-31", "AAA"] == pytest.approx(0.30)
    assert panel.loc["2021-04-29", "AAA"] == pytest.approx(0.30)
    assert panel.loc["2021-04-30", "AAA"] == pytest.approx(0.24)


def test_signal_weights_no_same_day_reentry_after_exit():
    module = _load_runner()
    z = pd.DataFrame(
        {"A": [-2.0, 1.0], "B": [0.0, 0.0], "C": [-3.0, 0.0]},
        index=pd.bdate_range("2021-01-04", periods=2),
    )
    weights = module.signal_weights(z, entry_z=1.0, exit_z=0.0, k=2, products=["A", "B", "C"])
    # A is long on day 1 (with C) and exits on day 2; it must be flat on
    # day 2, not re-enter as a short on the same day.
    assert weights.loc[weights.index[0], "A"] == pytest.approx(0.5)
    assert weights.loc[weights.index[1], "A"] == 0.0


def test_signal_weights_gross_normalized_and_signs():
    module = _load_runner()
    z = pd.DataFrame(
        {
            "long1": [-3.0, 0.0],
            "long2": [-2.0, 0.0],
            "short1": [3.0, 0.0],
            "short2": [2.0, 0.0],
            "flat": [0.0, 0.0],
        },
        index=pd.bdate_range("2021-01-04", periods=2),
    )
    weights = module.signal_weights(z, entry_z=1.0, exit_z=0.0, k=2, products=list(z.columns))
    first = weights.iloc[0]
    assert abs(first.abs().sum() - 1.0) < 1e-12
    assert first["long1"] > 0 and first["long2"] > 0
    assert first["short1"] < 0 and first["short2"] < 0
    assert first["flat"] == 0.0
    # k=2 caps each leg at two names; the flat name never trades.
    assert int((first != 0).sum()) == 4


def test_iter_grid_matches_preregistered_combinations():
    module = _load_runner()
    rows = list(module.iter_grid())
    assert len(rows) == 8
    assert {row["feature"] for row in rows} == {"gross_profitability"}
    assert {row["entry_z"] for row in rows} == {0.5, 1.0}
    assert {row["exit_z"] for row in rows} == {0.0}
    assert {row["k"] for row in rows} == {10, 20}
    assert {row["vol_target"] for row in rows} == {0.10, 0.15}


def test_coverage_guard_passes_with_sufficient_names():
    module = _load_runner()
    index = pd.bdate_range("2021-01-01", "2023-12-31")
    columns = [f"N{i}" for i in range(60)]
    features = pd.DataFrame(
        np.random.default_rng(0).normal(size=(len(index), len(columns))),
        index=index,
        columns=columns,
    )
    returns = pd.DataFrame(0.001, index=index, columns=columns)
    coverage = module.coverage_report(
        features,
        returns,
        columns,
        "2021-01-01",
        "2023-12-31",
        "2021-12-31",
        "2023-12-31",
    )
    assert coverage["passes"]
    assert coverage["train_covered"] and coverage["val_covered"]
    assert coverage["per_year_max_names"][2021] >= 40


def test_coverage_guard_defers_effective_start_until_sufficient_names():
    module = _load_runner()
    index = pd.bdate_range("2021-01-01", "2023-12-31")
    columns = [f"N{i}" for i in range(60)]
    features = pd.DataFrame(
        np.random.default_rng(1).normal(size=(len(index), len(columns))),
        index=index,
        columns=columns,
    )
    features.iloc[:200, :] = np.nan  # only 10 names in early 2021
    returns = pd.DataFrame(0.001, index=index, columns=columns)
    coverage = module.coverage_report(
        features,
        returns,
        columns,
        "2021-01-01",
        "2023-12-31",
        "2021-12-31",
        "2023-12-31",
    )
    assert coverage["passes"]
    assert coverage["effective_start"] > "2021-01-01"


def test_coverage_guard_fails_when_first_usable_after_train_end():
    module = _load_runner()
    index = pd.bdate_range("2021-01-01", "2023-12-31")
    columns = [f"N{i}" for i in range(60)]
    features = pd.DataFrame(
        np.random.default_rng(2).normal(size=(len(index), len(columns))),
        index=index,
        columns=columns,
    )
    features.iloc[:500, :] = np.nan  # first 40+ names only in 2022
    returns = pd.DataFrame(0.001, index=index, columns=columns)
    coverage = module.coverage_report(
        features,
        returns,
        columns,
        "2021-01-01",
        "2023-12-31",
        "2021-12-31",
        "2023-12-31",
    )
    assert not coverage["passes"]
    assert not coverage["train_covered"]


def test_run_backtest_end_to_end_synthetic_writes_artifact(tmp_path):
    module = _load_runner()
    rng = np.random.default_rng(7)
    index = pd.bdate_range("2011-01-03", "2023-12-29")
    columns = [f"S{i:03d}" for i in range(60)]
    features = pd.DataFrame(
        rng.normal(size=(len(index), len(columns))), index=index, columns=columns
    )
    returns = pd.DataFrame(
        rng.normal(scale=0.01, size=(len(index), len(columns))),
        index=index,
        columns=columns,
    )
    coverage = {
        "min_names": 40,
        "first_usable_refresh": str(index[0].date()),
        "effective_start": str(index[0].date()),
        "train_end": "2021-12-31",
        "val_end": "2023-12-31",
        "train_covered": True,
        "val_covered": True,
        "per_year_max_names": {2011: 60, 2022: 60, 2023: 60},
        "years_covered": [2011, 2022, 2023],
        "years_ok": True,
        "passes": True,
        "price_names_last": 60,
    }
    data_meta = {"universe_size": 60, "cost_one_way_bps": 5.0}
    summary = module.run_backtest(
        features, returns, columns, data_meta, coverage, out=str(tmp_path / "artifact")
    )
    artifact = tmp_path / "artifact"
    assert (artifact / "summary.json").exists()
    assert (artifact / "grid.csv").exists()
    assert (artifact / "data_meta.json").exists()
    assert (artifact / "coverage.json").exists()
    assert summary["grid_size"] == 8
    assert summary["gates_total"] == 8
    assert summary["verdict"] in {"ACCEPT", "REJECT"}
    written = json.loads((artifact / "summary.json").read_text())
    assert written["verdict"] == summary["verdict"]
    assert len(written["gates"]) == 8
