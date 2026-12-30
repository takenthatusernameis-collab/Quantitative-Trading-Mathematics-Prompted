"""Tests for the atomic results write and the merge/CLI guards in ``run_backtest_perf_profile.py``.

Covers the durability and failure-mode gaps of the ``--only``/``--out`` merge:
``write_results_csv`` replaces the target atomically and leaves no temp file
behind (including when the replace fails), ``merge_rows`` rejects a results CSV
missing a required column instead of producing a NaN-filled frame, and the CLI
exits 2 with a clear message rather than a traceback.  Offline and read-only
except for files under ``tmp_path``; no backtest is executed.
"""

from __future__ import annotations

import os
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


def _metrics(n_symbols: int, n_bars: int) -> dict:
    return {
        "n_symbols": n_symbols,
        "n_bars": n_bars,
        "asset_class": "equity",
        "allow_short": False,
        "max_leverage": 1.0,
        "elapsed_seconds": 1.25,
        "peak_memory_mb": 42.5,
        "trades": 37,
        "sharpe": 0.75,
        "total_return": 0.0125,
    }


def _key(row) -> tuple:
    return tuple(row[k] for k in KEY)


def _write(path: Path, frame: pd.DataFrame) -> None:
    path.write_text(frame.to_csv(index=False), encoding="utf-8")


def _tmp_files(directory: Path) -> list[str]:
    return sorted(path.name for path in directory.iterdir() if ".tmp-" in path.name)


# ---------------------------------------------------------------------------
# write_results_csv
# ---------------------------------------------------------------------------


def test_write_results_csv_replaces_target_and_leaves_no_temp(tmp_path):
    target = tmp_path / "results.csv"
    _write(target, _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)]))

    rbp.write_results_csv(
        _frame([(100, 2520, "equity", False, 1.0, 9.0, 9.0, 9, 0.9, 0.9)]), target
    )

    written = pd.read_csv(target)
    assert len(written) == 1
    assert written.loc[0, "n_symbols"] == 100
    assert written.loc[0, "total_return"] == pytest.approx(0.9)
    assert _tmp_files(tmp_path) == []


def test_write_results_csv_cleans_temp_when_replace_fails(tmp_path, monkeypatch):
    target = tmp_path / "results.csv"
    original = _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)])
    _write(target, original)

    def failing_replace(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(rbp.os, "replace", failing_replace)

    with pytest.raises(OSError):
        rbp.write_results_csv(
            _frame([(100, 2520, "equity", False, 1.0, 9.0, 9.0, 9, 0.9, 0.9)]), target
        )

    assert pd.read_csv(target).equals(original)
    assert _tmp_files(tmp_path) == []


def test_write_results_csv_creates_missing_parent(tmp_path):
    target = tmp_path / "nested" / "deeper" / "results.csv"
    rbp.write_results_csv(_frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)]), target)
    assert target.is_file()
    assert _tmp_files(tmp_path / "nested" / "deeper") == []


# ---------------------------------------------------------------------------
# merge_rows schema guard
# ---------------------------------------------------------------------------


def test_merge_rows_missing_required_column_raises():
    existing = _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)]).drop(
        columns=["total_return"]
    )
    with pytest.raises(ValueError, match="total_return"):
        rbp.merge_rows(existing, _frame([(100, 2520, "equity", False, 1.0, 9.0, 9.0, 9, 0.9, 0.9)]))


def test_merge_rows_missing_key_column_raises():
    existing = _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)]).drop(
        columns=["max_leverage"]
    )
    with pytest.raises(ValueError, match="max_leverage"):
        rbp.merge_rows(existing, _frame([(100, 2520, "equity", False, 1.0, 9.0, 9.0, 9, 0.9, 0.9)]))


def test_merge_rows_empty_frame_returns_new_without_schema_check():
    existing = pd.DataFrame(columns=[c for c in rbp.RESULT_COLUMNS if c != "sharpe"])
    new = _frame([(100, 2520, "equity", False, 1.0, 9.0, 9.0, 9, 0.9, 0.9)])
    result = rbp.merge_rows(existing, new)
    assert len(result) == 1
    assert _key(result.iloc[0]) == (100, 2520, "equity", False, 1.0)


# ---------------------------------------------------------------------------
# parse_cell
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["0,252", "-1,252", "100,0", "100,-252"])
def test_parse_cell_rejects_non_positive(bad):
    with pytest.raises(Exception, match="positive SYMBOLS,BARS"):
        rbp.parse_cell(bad)


# ---------------------------------------------------------------------------
# CLI merge path
# ---------------------------------------------------------------------------


def test_cli_only_merges_and_leaves_no_temp(tmp_path, monkeypatch, capsys):
    target = tmp_path / "results.csv"
    _write(
        target,
        _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)]),
    )

    monkeypatch.setattr(rbp, "run_benchmark", lambda *a, **k: _metrics(100, 2520))

    old_argv = sys.argv
    sys.argv = ["run_backtest_perf_profile.py", "--only", "100,2520", "--out", str(target)]
    try:
        assert rbp.main() is True
    finally:
        sys.argv = old_argv

    written = pd.read_csv(target)
    assert len(written) == 2
    assert (written["n_symbols"] == 100).sum() == 1
    assert (written["n_symbols"] == 10).sum() == 1
    assert written["total_return"].notna().all()
    assert _tmp_files(tmp_path) == []


def test_cli_only_with_invalid_schema_exits_2_and_leaves_file_untouched(
    tmp_path, monkeypatch, capsys
):
    target = tmp_path / "results.csv"
    existing = _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)]).drop(
        columns=["total_return"]
    )
    _write(target, existing)

    monkeypatch.setattr(rbp, "run_benchmark", lambda *a, **k: _metrics(100, 2520))

    old_argv = sys.argv
    sys.argv = ["run_backtest_perf_profile.py", "--only", "100,2520", "--out", str(target)]
    try:
        with pytest.raises(SystemExit) as excinfo:
            rbp.main()
    finally:
        sys.argv = old_argv

    assert excinfo.value.code == 2
    stderr = capsys.readouterr().err
    assert "cannot merge into" in stderr
    assert "total_return" in stderr
    assert pd.read_csv(target).equals(existing)
    assert _tmp_files(tmp_path) == []


def test_cli_only_cell_failure_exits_2_and_leaves_file_untouched(tmp_path, monkeypatch, capsys):
    target = tmp_path / "results.csv"
    _write(target, _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)]))

    def failing_benchmark(*a, **k):
        raise RuntimeError("engine exploded")

    monkeypatch.setattr(rbp, "run_benchmark", failing_benchmark)

    old_argv = sys.argv
    sys.argv = ["run_backtest_perf_profile.py", "--only", "10,252", "--out", str(target)]
    try:
        with pytest.raises(SystemExit) as excinfo:
            rbp.main()
    finally:
        sys.argv = old_argv

    assert excinfo.value.code == 2
    stderr = capsys.readouterr().err
    assert "benchmark failed" in stderr
    assert "engine exploded" in stderr
    assert pd.read_csv(target).equals(
        _frame([(10, 252, "equity", False, 1.0, 1.0, 1.0, 1, 0.1, 0.0)])
    )
    assert _tmp_files(tmp_path) == []


def test_cli_only_cell_failure_without_target_exits_2(tmp_path, monkeypatch):
    target = tmp_path / "results.csv"
    assert not target.exists()

    def failing_benchmark(*a, **k):
        raise RuntimeError("engine exploded")

    monkeypatch.setattr(rbp, "run_benchmark", failing_benchmark)

    old_argv = sys.argv
    sys.argv = ["run_backtest_perf_profile.py", "--only", "10,252", "--out", str(target)]
    try:
        with pytest.raises(SystemExit) as excinfo:
            rbp.main()
    finally:
        sys.argv = old_argv

    assert excinfo.value.code == 2
    assert not target.exists()
    assert _tmp_files(tmp_path) == []
