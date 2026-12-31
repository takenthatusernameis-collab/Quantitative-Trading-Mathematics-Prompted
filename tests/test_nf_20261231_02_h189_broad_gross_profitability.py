"""Dedicated tests for the H189 broad gross-profitability backtest
(``run_nf_20261231_02_h189_broad_gross_profitability.py``, NF-20261231-02).

The runner builds a PIT gross-profitability panel from SEC XBRL frames + per-CIK
companyconcept Assets and a yfinance price panel, then runs a bounded 8-combo
walk-forward.  These tests pin the pre-registered constants and grid without
touching network data (the full backtest requires SEC/yfinance fetch).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "run_nf_20261231_02_h189_broad_gross_profitability.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "nf_20261231_02_h189_broad_gross_profitability", RUNNER
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_constants():
    mod = _load_runner()
    assert mod.EXPERIMENT == "nf_20261231_02_h189_broad_gross_profitability"
    assert mod.NF_ID == "NF-20261231-02"
    assert mod.HYPOTHESIS == "H189 gross profitability cross-section (broad universe)"
    assert mod.START == "2011-01-03"
    assert mod.END == "2026-11-17"
    assert mod.TRAIN_END == "2021-12-31"
    assert mod.VAL_END == "2023-12-31"
    assert mod.MIN_NAMES == 40
    assert mod.MIN_ACTIVE_NAMES == 40
    assert mod.COST_ONE_WAY_BPS == 5.0
    assert mod.FRAMES_YEARS == tuple(range(2010, 2026))
    assert mod.REFERENCE == "2026-12-31"
    assert mod.FEATURES == ["gross_profitability"]


def test_grid_definition():
    mod = _load_runner()
    assert mod.GRID["feature"] == ["gross_profitability"]
    assert mod.GRID["entry_z"] == [0.5, 1.0]
    assert mod.GRID["exit_z"] == [0.0]
    assert mod.GRID["k"] == [10, 20]
    assert mod.GRID["vol_target"] == [0.10, 0.15]


def test_iter_grid_is_eight_bounded_combos():
    mod = _load_runner()
    combos = list(mod.iter_grid())
    assert len(combos) == 1 * 2 * 1 * 2 * 2 == 8
    for row in combos:
        assert row["feature"] == "gross_profitability"
        assert row["entry_z"] in {0.5, 1.0}
        assert row["exit_z"] == 0.0
        assert row["k"] in {10, 20}
        assert row["vol_target"] in {0.10, 0.15}
    # Cross-check the cartesian product is complete.
    expected = {
        frozenset(
            {
                "feature": "gross_profitability",
                "entry_z": float(entry_z),
                "exit_z": 0.0,
                "k": int(k),
                "vol_target": float(vol_target),
            }.items()
        )
        for entry_z in mod.GRID["entry_z"]
        for k in mod.GRID["k"]
        for vol_target in mod.GRID["vol_target"]
    }
    assert {frozenset(c.items()) for c in combos} == expected


def test_priority_maps():
    mod = _load_runner()
    assert mod.REV_PRIORITY == {
        "RevenueFromContractWithCustomerExcludingAssessedTax": 0,
        "Revenues": 1,
    }
    assert mod.COST_PRIORITY == {
        "CostOfGoodsAndServicesSold": 0,
        "CostOfGoodsSold": 1,
        "CostOfRevenue": 2,
        "CostsAndExpenses": 3,
    }
    assert "RevenueFromContractWithCustomerExcludingAssessedTax" in mod.REV_TAGS
    assert "CostOfGoodsAndServicesSold" in mod.COST_TAGS
