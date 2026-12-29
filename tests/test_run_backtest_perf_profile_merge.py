"""Tests for ``run_backtest_perf_profile.py`` row-merge and cell-parse helpers.

Covers the Cycle 1220 ``--only``/``--out`` feature:
``merge_rows`` replaces an existing cell, preserves the other cells, and an
idempotent repeat yields 0 duplicate keys; ``parse_cell`` accepts valid
``SYMBOLS,BARS`` cells and rejects invalid ones.

Offline and read-only: imports the script module and exercises pure functions
against in-memory frames; no backtest runs, no file writes.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import run_backtest_perf_profile as rbp  # noqa: E402

KEY = ["n_symbols", "n_bars", "asset_class", "allow_short", "max_leverage"]


def _frame(rows) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "n_symbols": r[0],
                "n_bars": r[1],
                "asset_class": r[2],
                "allow_short": r[3],
                "max_leverage": r[4],
                "elapsed_seconds": r[5],
                "peak_memory_mb": r[6],
                "trades": r[7],
                "sharpe": r[8],
                "total_return": r[9],
            }
            for r in rows
        ]
    )


def _key(row) -> tuple:
    return tuple(row[k] for k in KEY)


# ---------------------------------------------------------------------------
# parse_cell
# ---------------------------------------------------------------------------


def test_parse_cell_valid():
    assert rbp.parse_cell("500,2520") == (500, 2520)
    assert rbp.parse_cell("1,252") == (1, 252)
    assert rbp.parse_cell(" 10 , 1260 ") == (10, 1260)


def test_parse_cell_invalid():
    for bad in ["", "500", "abc", "500,abc", "abc,2520", "500,2520,extra", "x,y"]:
        with pytest.raises(argparse.ArgumentTypeError):
            rbp.parse_cell(bad)


# ---------------------------------------------------------------------------
# merge_rows
# ---------------------------------------------------------------------------


def test_merge_rows_empty_existing_returns_new():
    existing = _frame([])
    new = _frame([(100, 252, "equity", False, 1.0, 2.0, 10.0, 50, 1.0, 0.05)])
    result = rbp.merge_rows(existing, new)
    assert len(result) == 1
    assert _key(result.iloc[0]) == (100, 252, "equity", False, 1.0)


def test_merge_rows_replaces_existing_cell_preserves_others():
    existing = _frame(
        [
            (100, 252, "equity", False, 1.0, 1.0, 10.0, 50, 1.0, 0.05),
            (200, 252, "equity", False, 1.0, 3.0, 20.0, 100, 0.9, 0.04),
            (50, 1260, "equity", False, 1.0, 4.0, 30.0, 75, 0.8, 0.03),
        ]
    )
    new = _frame([(200, 252, "equity", False, 1.0, 9.0, 99.0, 999, 0.5, 0.01)])
    result = rbp.merge_rows(existing, new)

    # Same row count: the (200, 252) cell replaced in place, others kept.
    assert len(result) == 3
    by_key = {_key(r): r for _, r in result.iterrows()}
    assert by_key[(100, 252, "equity", False, 1.0)]["elapsed_seconds"] == 1.0
    assert by_key[(200, 252, "equity", False, 1.0)]["elapsed_seconds"] == 9.0
    assert by_key[(50, 1260, "equity", False, 1.0)]["elapsed_seconds"] == 4.0


def test_merge_rows_appends_new_cell():
    existing = _frame([(100, 252, "equity", False, 1.0, 1.0, 10.0, 50, 1.0, 0.05)])
    new = _frame([(500, 2520, "equity", False, 1.0, 96.0, 447.0, 648715, 0.269, 0.0704)])
    result = rbp.merge_rows(existing, new)
    assert len(result) == 2
    assert {_key(r) for _, r in result.iterrows()} == {
        (100, 252, "equity", False, 1.0),
        (500, 2520, "equity", False, 1.0),
    }


def test_merge_rows_idempotent_repeat_zero_duplicate_keys():
    existing = _frame([(100, 252, "equity", False, 1.0, 1.0, 10.0, 50, 1.0, 0.05)])
    new = _frame([(100, 252, "equity", False, 1.0, 2.0, 20.0, 100, 0.9, 0.04)])
    once = rbp.merge_rows(existing, new)
    twice = rbp.merge_rows(once, new)
    assert len(once) == 1
    assert len(twice) == 1
    assert twice.duplicated(subset=KEY).sum() == 0


def test_merge_rows_multiple_keys_dedup_on_repeat():
    existing = _frame(
        [
            (100, 252, "equity", False, 1.0, 1.0, 10.0, 50, 1.0, 0.05),
            (200, 252, "equity", False, 1.0, 3.0, 20.0, 100, 0.9, 0.04),
        ]
    )
    new = _frame(
        [
            (200, 252, "equity", False, 1.0, 9.0, 99.0, 999, 0.5, 0.01),
            (500, 2520, "equity", False, 1.0, 96.0, 447.0, 648715, 0.269, 0.0704),
        ]
    )
    result = rbp.merge_rows(existing, new)
    assert len(result) == 3
    assert result.duplicated(subset=KEY).sum() == 0
    again = rbp.merge_rows(result, new)
    assert len(again) == 3
    assert again.duplicated(subset=KEY).sum() == 0
