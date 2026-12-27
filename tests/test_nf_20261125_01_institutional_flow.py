from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "nf_20261125_01", ROOT / "run_nf_20261125_01_institutional_flow.py"
)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def test_constants_match_preregistration():
    assert mod.EXPERIMENT == "nf_20261125_01_institutional_flow"
    assert mod.NF_ID == "NF-20261125-01"
    assert mod.HYPOTHESIS == "H200"
    assert mod.START == "2015-01-01"
    assert mod.END == "2026-11-25"
    assert mod.TRAIN_END == "2021-12-31"
    assert mod.VAL_END == "2023-12-31"
    assert mod.COST_ONE_WAY_BPS == 5.0
    assert mod.GATES == mod.h184.GATES
    assert set(mod.INSTITUTIONS) == {"0001067983", "0001610520", "0001103653"}


def test_bounded_grid_is_eight_declared_combos():
    combos = list(mod.iter_grid())
    assert len(combos) == 2 * 1 * 2 * 2 == 8
    for row in combos:
        assert row["exit_z"] == 0.0
        assert row["entry_z"] in {0.5, 1.0}
        assert row["k"] in {10, 20}
        assert row["vol_target"] in {0.10, 0.15}


def test_cross_sectional_z_zero_mean_unit_std():
    calendar = pd.bdate_range("2020-01-01", periods=5)
    frame = pd.DataFrame(
        np.array([[1.0, 2.0, 3.0, 4.0, 5.0]] * len(calendar)),
        index=calendar,
        columns=list("ABCDE"),
    )
    # build_flow_signal_panel's internal z is not exported; test the exported
    # signal_weights direction instead (long top z, short bottom z).
    z = pd.DataFrame(
        np.array([[2.0, 1.0, 0.0, -1.0, -2.0]] * len(calendar)),
        index=calendar,
        columns=list("ABCDE"),
    )
    weights = mod.signal_weights(z, entry_z=1.0, exit_z=0.0, k=1, tickers=list("ABCDE"))
    assert weights.iloc[0]["A"] == 0.5
    assert weights.iloc[0]["E"] == -0.5


def test_walk_forward_score_short_train_returns_sentinel():
    calendar = pd.bdate_range("2020-01-01", periods=10)
    products = ["A", "B", "C"]
    signal = pd.DataFrame(
        np.random.default_rng(7).normal(0, 1, size=(len(calendar), len(products))),
        index=calendar,
        columns=products,
    )
    returns = pd.DataFrame(
        np.random.default_rng(8).normal(0, 0.01, size=(len(calendar), len(products))),
        index=calendar,
        columns=products,
    )
    params = {"entry_z": 1.0, "exit_z": 0.0, "k": 1, "vol_target": 0.10}
    assert mod.walk_forward_score(signal, params, returns, products, calendar) == -999.0


def test_assess_signal_coverage_flags_degenerate_train():
    calendar = pd.bdate_range("2015-01-01", periods=10)
    train = calendar[:6]
    signal = pd.DataFrame({"A": [np.nan] * 6 + [1.0] * 4}, index=calendar)
    grid = pd.DataFrame({"wf_train_sharpe": [0.0] * 8})
    cov = mod.assess_signal_coverage(signal, train, grid)
    assert bool(cov["grid_all_zero"]) is True
    assert int(cov["train_signal_days"]) == 0
    assert cov["first_signal_date"] is not None


def test_assess_signal_coverage_valid_train():
    calendar = pd.bdate_range("2015-01-01", periods=1000)
    train = calendar[:600]
    signal = pd.DataFrame(
        {"A": np.random.default_rng(0).normal(size=len(calendar))}, index=calendar
    )
    grid = pd.DataFrame({"wf_train_sharpe": [0.3, -0.1, 0.05]})
    cov = mod.assess_signal_coverage(signal, train, grid)
    assert bool(cov["grid_all_zero"]) is False
    assert int(cov["train_signal_days"]) == len(train)
    assert np.isfinite(float(cov["best_train_sharpe"]))


def test_validate_signal_coverage_raises_on_degenerate_train():
    base = {
        "first_signal_date": "2015-01-01",
        "train_signal_days": 1676,
        "train_rows": 1827,
        "grid_rows": 8,
        "grid_all_zero": False,
        "best_train_sharpe": -0.26,
    }
    mod.validate_signal_coverage(base)  # valid: no raise

    bad = dict(base)
    bad["first_signal_date"] = "2022-01-01"
    with pytest.raises(RuntimeError):
        mod.validate_signal_coverage(bad)

    bad = dict(base)
    bad["train_signal_days"] = 0
    with pytest.raises(RuntimeError):
        mod.validate_signal_coverage(bad)

    bad = dict(base)
    bad["grid_all_zero"] = True
    with pytest.raises(RuntimeError):
        mod.validate_signal_coverage(bad)

    bad = dict(base)
    bad["best_train_sharpe"] = 0.0
    with pytest.raises(RuntimeError):
        mod.validate_signal_coverage(bad)


def test_main_missing_map_raises_without_network(tmp_path):
    with pytest.raises(FileNotFoundError):
        mod.main(out=str(tmp_path / "out"), map_path=tmp_path / "absent.json")


def test_artifact_summary_exists_and_verdict():
    import glob

    artifacts = glob.glob(
        str(
            ROOT
            / ".experiments"
            / "nf_runs"
            / "nf_20261125_01_institutional_flow_*"
            / "summary.json"
        )
    )
    if not artifacts:
        import pytest

        pytest.skip("H200 artifact not yet generated")
    with open(max(artifacts)) as handle:
        summary = json.load(handle)
    assert summary["experiment"] == "nf_20261125_01_institutional_flow"
    assert summary["hypothesis"] == "H200"
    assert summary["verdict"] in {"ACCEPT", "REJECT"}
    assert summary["gates_total"] == 8
    assert summary["integrity"]["src_qtr_unchanged"] is True
    assert summary["integrity"]["gate_weakening"] is False


def test_artifact_coverage_meta_passes_guard():
    import glob

    metas = glob.glob(
        str(
            ROOT
            / ".experiments"
            / "nf_runs"
            / "nf_20261125_01_institutional_flow_h200_correction_*"
            / "data_meta.json"
        )
    )
    if not metas:
        pytest.skip("H200 coverage-corrected artifact not yet generated")
    with open(max(metas)) as handle:
        meta = json.load(handle)
    assert meta["coverage_enforced"] is True
    assert meta["grid_rows"] == 8
    assert meta["map_tickers"] >= 200

    grids = glob.glob(
        str(
            ROOT
            / ".experiments"
            / "nf_runs"
            / "nf_20261125_01_institutional_flow_h200_correction_*"
            / "grid.csv"
        )
    )
    assert len(grids) == 1
    grid = pd.read_csv(grids[0])
    assert len(grid) == 8
    assert np.isfinite(grid["wf_train_sharpe"]).all()
    assert (grid["wf_train_sharpe"] != 0).any()
    assert float(grid["wf_train_sharpe"].max()) == pytest.approx(
        meta["best_train_sharpe"], rel=1e-6
    )

    coverage = {
        "first_signal_date": meta["first_signal_date"],
        "train_signal_days": meta["train_signal_days"],
        "train_rows": meta["train_rows"],
        "grid_rows": meta["grid_rows"],
        "grid_all_zero": meta["grid_all_zero"],
        "best_train_sharpe": meta["best_train_sharpe"],
    }
    mod.validate_signal_coverage(coverage)
