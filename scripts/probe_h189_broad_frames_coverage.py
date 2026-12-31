#!/usr/bin/env python3
"""Measure whether H189 (gross profitability) is executable on the broad
S&P 500/400/600 universe.

Background
----------
H189 (NF-20261120-03) was declared data-blocked because revenue AND a cost tag
must be reported on the same 10-K fiscal-year end to form gross margin, and the
two candidate cost tags cover only 28/100 (``CostOfRevenue``) / 29/100
(``CostOfGoodsSold``) of the 100-name S&P 100 snapshot -- below the 40-name
minimum for a cross-section. A later re-check on the SEC XBRL ``frames`` API plus
a per-CIK ``submissions`` PIT join used the *same 100-name snapshot* and still
found only 39 names ever / 32 simultaneous, so H189 was recorded as
data-blocked on every free PIT source measured so far.

That measurement never covered the broad universe (~1502 names: S&P 500/400/600)
that the repo built for H199. The ``frames`` API returns every filer's value for
one concept/period in a single request, and the ``submissions`` API supplies the
accession -> filingDate join needed for point-in-time compliance. This probe
extends the H189 frames coverage measurement to the broad universe and reports
whether a >=40-name simultaneous PIT cross-section exists.

This is a *universe variant* of the existing blocked hypothesis H189, not a new
strategy family (Strategy-Family Expansion Directive section 2). It reads no
returns and runs no backtest; it only measures data coverage. If the coverage
gate clears, the next step is a guarded broad-universe H189 execution.

Design / safety
---------------
* Read-only with respect to experiment artifacts; writes only a JSON summary
  under ``.cache/`` (git-ignored) or the path passed via ``--artifact``.
* Every network layer is injectable (``fetch_fn``) so the offline tests make no
  request and do not import yfinance (avoiding google.protobuf's module-level
  DeprecationWarning under ``-W error``).
* Incremental and resumable: ``frames`` responses and per-CIK ``submissions``
  are cached under ``.cache/xbrl_frames``; a rerun reuses them and fetches only
  missing CIKs.
* Rate limiting: a pause is inserted between SEC requests when run live
  (``fetch_fn is None``); offline tests skip the pause.
* Exit code is 0 when broad-universe PIT simultaneous coverage clears
  ``--min-names`` (default 40), non-zero otherwise, so a data-blocked result is
  visible in CI rather than silently green.

Usage
-----
    python scripts/probe_h189_broad_frames_coverage.py
    python scripts/probe_h189_broad_frames_coverage.py --universes sp500
    python scripts/probe_h189_broad_frames_coverage.py --years 2018 2025 --min-names 40
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import probe_broad_universe_availability as broad_probe  # noqa: E402
import probe_sec_xbrl_frames_coverage as frames_probe  # noqa: E402

CACHE_DIR = frames_probe.CACHE_DIR
DEFAULT_YEARS = (2016, 2025)
DEFAULT_REFERENCE = "2026-12-22"
DEFAULT_MIN_NAMES = frames_probe.MIN_NAMES
DEFAULT_ARTIFACT = Path(".cache") / "h189_broad_frames_coverage.json"
ALL_UNIVERSES = ("sp500", "sp400", "sp600")

TAGS: dict[str, str] = {
    tag: tag
    for tag in (
        *frames_probe.REVENUE_TAGS,
        *frames_probe.GROSS_PROFIT_TAGS,
        *frames_probe.COST_TAGS,
    )
}

PAIRS = [
    (rev, other)
    for rev in frames_probe.REVENUE_TAGS
    for other in (*frames_probe.GROSS_PROFIT_TAGS, *frames_probe.COST_TAGS)
]


def _make_paced_fetch_json(original):
    """Return a copy of ``original`` that pauses before each SEC request."""

    def _paced(url: str, cache: Path | None = None, retries: int = 3):
        time.sleep(frames_probe.REQUEST_PAUSE_S)
        return original(url, cache, retries)

    return _paced


def _broad_tickers(universes: str) -> set[str]:
    constituents = broad_probe.fetch_constituents()
    if universes == "all":
        selected: set[str] = set()
        for names in constituents.values():
            selected.update(names)
        return selected
    keep = set(universes.split(","))
    selected = set()
    for name in keep:
        selected.update(constituents.get(name, []))
    return selected


def _frame_rows_for_year(
    year: int,
    broad_ciks: set[int],
) -> pd.DataFrame:
    """All (10-K, any filing date) annual facts for broad-universe CIKs."""
    rows: list[dict] = []
    for tag in TAGS:
        for point in frames_probe._frame(f"CY{year}", tag):
            cik = int(point["cik"])
            if cik not in broad_ciks:
                continue
            rows.append(
                {
                    "cik": cik,
                    "end": point["end"],
                    "accn": point["accn"],
                    "tag": tag,
                    "val": float(point["val"]),
                }
            )
    return pd.DataFrame(rows)


def _annotate_filings(
    rows: pd.DataFrame,
    submissions: dict[int, dict[str, tuple[str, str]]],
) -> pd.DataFrame:
    """Join accession -> (form, filingDate) and keep 10-K/10-K/A facts."""
    if not len(rows):
        return pd.DataFrame(columns=["cik", "end", "filed", "tag", "val"])
    annotated: list[dict] = []
    for record in rows.to_dict("records"):
        info = submissions.get(int(record["cik"]), {}).get(frames_probe._norm_accn(record["accn"]))
        if info is None:
            continue
        form, filed = info
        if form not in ("10-K", "10-K/A"):
            continue
        annotated.append(
            {
                "cik": int(record["cik"]),
                "end": record["end"],
                "filed": filed,
                "tag": record["tag"],
                "val": record["val"],
            }
        )
    return pd.DataFrame(annotated, columns=["cik", "end", "filed", "tag", "val"])


def _paired_counts(
    rows: pd.DataFrame,
    reference: str | None,
) -> tuple[set[int], dict[int, int], dict[str, int]]:
    """Return (names ever, per-year simultaneous counts, best pairing stats)."""
    if reference is not None:
        rows = rows[rows["filed"] <= reference]
    paired_names: set[int] = set()
    per_year: dict[int, int] = {}
    best_pairing: dict[str, int] = {"pairing": None, "simultaneous": 0}
    if not len(rows):
        return paired_names, per_year, best_pairing
    for year, group in rows.groupby(rows["end"].str[:4].astype(int)):
        per_year[year] = 0
        for rev, other in PAIRS:
            rev_rows = group[group["tag"] == rev][["cik", "end"]].drop_duplicates()
            other_rows = group[group["tag"] == other][["cik", "end"]].drop_duplicates()
            if not len(rev_rows) or not len(other_rows):
                continue
            merged = rev_rows.merge(other_rows, on=["cik", "end"], how="inner")
            count = int(merged["cik"].nunique())
            if count > per_year[year]:
                per_year[year] = count
            if count > best_pairing["simultaneous"]:
                best_pairing = {"pairing": f"{rev} x {other}", "simultaneous": count}
            paired_names.update(merged["cik"].unique())
    return paired_names, per_year, best_pairing


def run(
    years: tuple[int, int] = DEFAULT_YEARS,
    universes: str = "all",
    reference: str = DEFAULT_REFERENCE,
    min_names: int = DEFAULT_MIN_NAMES,
    artifact: Path | None = DEFAULT_ARTIFACT,
    fetch_fn=None,
) -> int:
    """Measure broad-universe H189 coverage; return the process exit code."""
    paced = fetch_fn is None
    original_fetch_json = frames_probe._fetch_json
    if paced:
        frames_probe._fetch_json = _make_paced_fetch_json(original_fetch_json)  # type: ignore[assignment]
    try:
        tickers = _broad_tickers(universes)
        if not tickers:
            print("no broad-universe tickers resolved", file=sys.stderr)
            return 1
        ticker_map = frames_probe._ticker_map()
        broad_ciks = {cik for ticker, cik in ticker_map.items() if ticker in tickers}

        candidate_ciks: set[int] = set()
        per_year_rows: dict[int, pd.DataFrame] = {}
        for year in range(years[0], years[1] + 1):
            rows = _frame_rows_for_year(year, broad_ciks)
            per_year_rows[year] = rows
            if len(rows):
                candidate_ciks.update(int(c) for c in rows["cik"].unique())

        submissions = {cik: frames_probe._submissions(cik, CACHE_DIR) for cik in candidate_ciks}

        annotated: dict[int, pd.DataFrame] = {
            year: _annotate_filings(rows, submissions) for year, rows in per_year_rows.items()
        }
        all_rows = (
            pd.concat(annotated.values(), ignore_index=True)
            if any(len(df) for df in annotated.values())
            else pd.DataFrame(columns=["cik", "end", "filed", "tag", "val"])
        )

        ever_names, ever_per_year, ever_best = _paired_counts(all_rows, None)
        pit_names, pit_per_year, pit_best = _paired_counts(all_rows, reference)
        pit_simultaneous = max(pit_per_year.values()) if pit_per_year else 0
        executable = pit_simultaneous >= min_names

        summary = {
            "source": "SEC XBRL frames + submissions accession->filingDate join",
            "universe": universes,
            "universe_tickers": len(tickers),
            "resolved_broad_ciks": len(broad_ciks),
            "years": [years[0], years[1]],
            "reference": reference,
            "min_names_required": min_names,
            "tags": list(TAGS),
            "ever_paired_names": len(ever_names),
            "ever_max_simultaneous": max(ever_per_year.values()) if ever_per_year else 0,
            "ever_best_pairing": ever_best,
            "pit_safe_paired_names": len(pit_names),
            "pit_safe_max_simultaneous": pit_simultaneous,
            "pit_safe_best_pairing": pit_best,
            "per_year_pit_simultaneous": pit_per_year,
            "executable": executable,
            "notes": (
                "frames carries accn but no filing date; submissions supplies the "
                "accn->filingDate join. PIT applies the fixed reference date to "
                "every fact; a live backtest must apply the per-rebalance PIT date. "
                "Coverage is name-level, not a per-rebalance panel."
            ),
        }
        if artifact is not None:
            artifact = Path(artifact)
            artifact.parent.mkdir(parents=True, exist_ok=True)
            artifact.write_text(json.dumps(summary, indent=2))
            print(f"Wrote {artifact}")
        print(
            f"Broad universe: {len(tickers)} tickers, {len(broad_ciks)} resolved CIKs; "
            f"PIT simultaneous max {pit_simultaneous} "
            f"(best {pit_best['pairing']}) / min {min_names} -> "
            f"{'EXECUTABLE' if executable else 'DATA-BLOCKED'}"
        )
        print(
            f"  ever paired names: {len(ever_names)} "
            f"(max simultaneous {max(ever_per_year.values()) if ever_per_year else 0})"
        )
        print(f"  PIT-safe paired names: {len(pit_names)}")
        return 0 if executable else 1
    finally:
        if paced:
            frames_probe._fetch_json = original_fetch_json  # type: ignore[assignment]


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--years",
        nargs=2,
        type=int,
        default=DEFAULT_YEARS,
        metavar=("START", "END"),
    )
    parser.add_argument(
        "--universes",
        default="all",
        help="comma-separated subset of sp500,sp400,sp600, or 'all'",
    )
    parser.add_argument("--reference", default=DEFAULT_REFERENCE)
    parser.add_argument("--min-names", type=int, default=DEFAULT_MIN_NAMES)
    parser.add_argument("--artifact", default=str(DEFAULT_ARTIFACT))
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="do not write the JSON summary (still prints the verdict)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    artifact = None if args.no_write else Path(args.artifact)
    return run(
        years=(args.years[0], args.years[1]),
        universes=args.universes,
        reference=args.reference,
        min_names=args.min_names,
        artifact=artifact,
    )


if __name__ == "__main__":
    raise SystemExit(main())
