#!/usr/bin/env python3
"""Diagnose whether H199's SEC frame window covers its pre-registered train/val periods.

H199 pre-registers a 2015-01-01 -> 2026-11-21 sample with train ending
2021-12-31 and validation ending 2023-12-31, but the runner fetches only the
12 most recent completed SEC quarters (``frame_periods(12)``).  With the
90-day PIT lag, the first usable shares refresh is 2024-03-31, so the train
and validation windows contain zero market-cap observations.  The committed
artifact's grid is therefore all-zero and its selected parameters are the
first grid row, not a walk-forward choice.

This script reports that condition from the committed artifact and the frame
calendar.  It is read-only: it never modifies the artifact, the runner, or
any frozen number.  ``--strict`` exits 1 when the walk-forward is invalid so
a future run can fail loudly instead of publishing a degenerate selection.

Usage:
    python scripts/diagnose_h199_feature_coverage.py
    python scripts/diagnose_h199_feature_coverage.py --json --strict
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_PREFIX = "nf_20261122_04_size_premium_"
PIT_LAG_DAYS = 90
DEFAULT_N_QUARTERS = 12


def frame_periods(n_quarters: int, end: dt.date) -> list[str]:
    """Return the ``n_quarters`` most recently completed quarters, newest first.

    Mirrors ``scripts.probe_broad_universe_shares_availability.frame_periods``;
    the test pins the two implementations against each other.
    """
    year, quarter = end.year, (end.month - 1) // 3 + 1
    quarter -= 1
    if quarter == 0:
        quarter, year = 4, year - 1
    periods: list[str] = []
    for _ in range(max(0, int(n_quarters))):
        periods.append(f"CY{year}Q{quarter}I")
        quarter -= 1
        if quarter == 0:
            quarter, year = 4, year - 1
    return periods


def period_end(period: str) -> pd.Timestamp:
    """Return the calendar end of a ``CYYYYYQQI`` SEC frames period."""
    year = int(period[2:6])
    quarter = int(period[7])
    return pd.Timestamp(year=year, month=(quarter - 1) * 3 + 3, day=1) + pd.offsets.MonthEnd(0)


def first_usable_refresh(
    periods: list[str], pit_lag_days: int = PIT_LAG_DAYS
) -> pd.Timestamp | None:
    """First month-end whose PIT cutoff reaches the earliest available frame.

    ``build_monthly_shares_panel`` refreshes at month-ends and keeps the latest
    observation with ``end <= month_end - pit_lag_days``, so a frame is first
    usable at the first month-end on/after its instant end plus the lag.
    """
    if not periods:
        return None
    earliest_end = min(period_end(p) for p in periods)
    candidate = earliest_end + pd.Timedelta(days=pit_lag_days)
    return candidate + pd.offsets.MonthEnd(0)


def assess_coverage(
    periods: list[str],
    *,
    pit_lag_days: int = PIT_LAG_DAYS,
    data_start: pd.Timestamp,
    data_end: pd.Timestamp,
    train_end: pd.Timestamp,
    val_end: pd.Timestamp,
) -> dict[str, Any]:
    """Assess frame coverage of the pre-registered train/val windows."""
    first_usable = first_usable_refresh(periods, pit_lag_days)
    train_covered = first_usable is not None and first_usable <= train_end
    val_covered = first_usable is not None and first_usable <= val_end
    return {
        "n_quarters": len(periods),
        "first_period": periods[-1] if periods else None,
        "last_period": periods[0] if periods else None,
        "first_usable_refresh_date": (
            first_usable.date().isoformat() if first_usable is not None else None
        ),
        "data_start": data_start.date().isoformat(),
        "data_end": data_end.date().isoformat(),
        "train_end": train_end.date().isoformat(),
        "val_end": val_end.date().isoformat(),
        "train_covered": bool(train_covered),
        "val_covered": bool(val_covered),
        "coverage_insufficient": bool(not (train_covered and val_covered)),
        "pit_lag_days": pit_lag_days,
    }


def _artifact_summaries() -> list[tuple[Path, dict]]:
    summaries: list[tuple[Path, dict]] = []
    for path in sorted(ROOT.glob(f".experiments/nf_runs/{ARTIFACT_PREFIX}*/summary.json")):
        try:
            summaries.append((path.parent, json.loads(path.read_text())))
        except (OSError, json.JSONDecodeError):
            continue
    return summaries


def _latest_artifact() -> tuple[Path, dict]:
    summaries = _artifact_summaries()
    if not summaries:
        raise FileNotFoundError(f"no {ARTIFACT_PREFIX}*/summary.json under .experiments/nf_runs/")
    return max(summaries, key=lambda item: item[1].get("timestamp_utc", ""))


def _grid_scores(artifact_dir: Path) -> list[float]:
    path = artifact_dir / "grid.csv"
    if not path.exists():
        return []
    frame = pd.read_csv(path)
    if "wf_train_sharpe" not in frame:
        return []
    return [float(value) for value in frame["wf_train_sharpe"] if pd.notna(value)]


def diagnose(artifact_dir: Path | None = None) -> dict[str, Any]:
    """Return the coverage/selection report for an H199 artifact (latest by default)."""
    if artifact_dir is None:
        artifact_dir, summary = _latest_artifact()
    else:
        artifact_dir = Path(artifact_dir)
        summary = json.loads((artifact_dir / "summary.json").read_text())

    data = summary.get("data", {})
    periods = frame_periods(
        int(data.get("frames_periods", DEFAULT_N_QUARTERS)),
        dt.date.fromisoformat(data["end"]),
    )
    coverage = assess_coverage(
        periods,
        data_start=pd.Timestamp(data["start"]),
        data_end=pd.Timestamp(data["end"]),
        train_end=pd.Timestamp(data["train_end"]),
        val_end=pd.Timestamp(data["val_end"]),
    )

    scores = _grid_scores(artifact_dir)
    selection_degenerate = bool(scores) and all(score == 0.0 for score in scores)
    val = summary.get("val") or {}
    val_flat = bool(float(val.get("sharpe", 0.0)) == 0.0 and int(val.get("trades", 0)) == 0)

    coverage["artifact"] = str(artifact_dir.relative_to(ROOT))
    coverage["hypothesis"] = summary.get("hypothesis")
    coverage["selected"] = summary.get("selected")
    coverage["wf_train_sharpe"] = summary.get("wf_train_sharpe")
    coverage["selection_degenerate"] = selection_degenerate
    coverage["val_flat"] = val_flat
    coverage["walk_forward_invalid"] = bool(
        coverage["coverage_insufficient"] and (selection_degenerate or val_flat)
    )
    return coverage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--json", action="store_true", help="emit JSON instead of a human-readable summary"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when the walk-forward is invalid",
    )
    args = parser.parse_args(argv)
    try:
        report = diagnose()
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("H199 feature-coverage diagnostic")
        print(f"  artifact: {report['artifact']}")
        print(
            f"  frames: {report['n_quarters']} quarters "
            f"({report['first_period']}..{report['last_period']})"
        )
        print(f"  first usable refresh: {report['first_usable_refresh_date']}")
        print(f"  train covered: {report['train_covered']}; val covered: {report['val_covered']}")
        print(
            f"  selection degenerate: {report['selection_degenerate']}; "
            f"val flat: {report['val_flat']}"
        )
        print(f"  walk_forward_invalid: {report['walk_forward_invalid']}")

    if args.strict and report["walk_forward_invalid"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
