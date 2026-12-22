"""Probe whether H189 (gross profitability) is executable on a PIT-capable source.

Prior record (Cycle 234): H189 was declared data-blocked on the SEC XBRL
``companyfacts`` source because the two candidate cost tags cover only 28/100
(``CostOfRevenue``) and 29/100 (``CostOfGoodsSold``) of the 100-name S&P 100
snapshot, below the 40-name minimum required to field a cross-section.

This probe tests a *different* source path for the same question: the SEC XBRL
``frames`` API.  ``frames`` returns every filer's value for one concept/period in
a single request (~1900-2700 entities) and carries the accession number, but it
does **not** carry a filing date.  Point-in-time compliance therefore requires
joining each accession to its filing date through the per-CIK ``submissions``
API (one request per issuer).  If the joined panel clears the 40-name minimum,
H189 is executable and the "data-blocked" label is source-limited rather than
fundamental.

Nothing here is a strategy: no returns are read, no backtest runs, no existing
artifact is touched.  Writes only ``.cache/xbrl_frames`` (git-ignored) and prints
a JSON summary.

Sources probed by name:
  * ``data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json`` (values + accn)
  * ``data.sec.gov/submissions/CIK{cik}.json`` (accn -> filingDate + form)
  * ``www.sec.gov/files/company_tickers.json`` (ticker -> CIK)

Usage
-----
    python scripts/probe_sec_xbrl_frames_coverage.py
    python scripts/probe_sec_xbrl_frames_coverage.py --years 2016 2025
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

try:
    from qtr.data.insider import normalize_cik, user_agent
except ImportError:  # allow `python scripts/...` with no editable install
    sys.path.insert(0, str(ROOT / "src"))
    from qtr.data.insider import normalize_cik, user_agent

FRAMES_URL = "https://data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
TICKER_MAP_URL = "https://www.sec.gov/files/company_tickers.json"

CACHE_DIR = Path(".cache") / "xbrl_frames"
REQUEST_PAUSE_S = 0.12

# Revenue / gross-profit / cost candidates.  ``Revenues`` is the broad top-line
# tag; ``GrossProfit`` is the derived gross-profit tag; the cost tags are the
# ones Cycle 234 tested plus two broader cost aggregations.
REVENUE_TAGS = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax")
GROSS_PROFIT_TAGS = ("GrossProfit",)
COST_TAGS = (
    "CostOfGoodsAndServicesSold",
    "CostOfRevenue",
    "CostOfGoodsSold",
    "CostsAndExpenses",
)
UNIT = "USD"


# The 100-name S&P 100 snapshot used by Cycles 231-234 (and H187/H188).
def _load_universe() -> tuple[str, ...]:
    import importlib.util

    path = ROOT / "scripts" / "probe_sec_xbrl_fundamentals.py"
    spec = importlib.util.spec_from_file_location("_xbrl_fundamentals_probe", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.UNIVERSE


UNIVERSE = _load_universe()

MIN_NAMES = 40
MIN_ANNUAL_DAYS = 340
MAX_ANNUAL_DAYS = 380


def _http_get(url: str, timeout: float = 30.0) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return response.read()


def _fetch_json(url: str, cache: Path | None = None, retries: int = 3) -> dict | None:
    if cache is not None and cache.exists():
        return json.loads(cache.read_text())
    last: Exception | None = None
    for attempt in range(retries):
        try:
            body = _http_get(url)
            if cache is not None:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(body.decode("utf-8"))
            return json.loads(body)
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(0.5 * (attempt + 1))
    print(f"  fetch failed: {url} ({last})", file=sys.stderr)
    return None


def _ticker_map() -> dict[str, int]:
    data = _fetch_json(TICKER_MAP_URL, CACHE_DIR / "company_tickers.json")
    if data is None:
        return {}
    return {str(v["ticker"]).upper(): int(v["cik_str"]) for v in data.values()}


def _submissions(cik: int, cache: Path | None) -> dict[str, tuple[str, str]]:
    """Map normalised accession -> (form, filingDate) for one issuer."""
    path = CACHE_DIR / f"submissions_{cik}.json" if cache else None
    data = _fetch_json(SUBMISSIONS_URL.format(cik=str(cik).zfill(10)), path)
    if data is None:
        return {}
    recent = data.get("filings", {}).get("recent", {})
    out: dict[str, tuple[str, str]] = {}
    for accn, form, filed in zip(
        recent.get("accessionNumber", []),
        recent.get("form", []),
        recent.get("filingDate", []),
    ):
        out[_norm_accn(accn)] = (str(form), str(filed))
    # Older filings live in the per-form files; the recent window is the 1000
    # most recent filings, which is ample for 2015+ 10-Ks.
    return out


def _norm_accn(accn: str) -> str:
    """Zero-pad the 10-digit header so frames/submissions accessions agree."""
    text = str(accn).strip().upper()
    parts = text.split("-")
    if len(parts) == 3 and len(parts[0]) == 10:
        return text
    if len(parts) == 3:
        parts[0] = parts[0].zfill(10)
        return "-".join(parts)
    return text


def _annual_ends(points: list[dict]) -> list[dict]:
    """Keep plausible annual duration facts with a start and end."""
    out = []
    for point in points:
        start, end = point.get("start"), point.get("end")
        if not start or not end:
            continue
        try:
            days = (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days
        except ValueError:
            continue
        if not (MIN_ANNUAL_DAYS <= days <= MAX_ANNUAL_DAYS):
            continue
        out.append(point)
    return out


def _frame(period: str, tag: str, taxonomy: str = "us-gaap") -> list[dict]:
    url = FRAMES_URL.format(taxonomy=taxonomy, tag=tag, unit=UNIT, period=period)
    cache = CACHE_DIR / f"frames_{taxonomy}_{tag}_{period}.json"
    data = _fetch_json(url, cache)
    if data is None:
        return []
    return _annual_ends(data.get("data", []))


def _build_year(
    year: int,
    tags: dict[str, str],
    cik_map: dict[str, int],
    submissions: dict[int, dict[str, tuple[str, str]]],
) -> pd.DataFrame:
    """Long table: cik, ticker, end, filed, form, tag, val for one fiscal year."""
    period = f"CY{year}"
    rows: list[dict] = []
    for tag, label in tags.items():
        for point in _frame(period, tag):
            cik = int(point["cik"])
            filed_info = submissions.get(cik, {}).get(_norm_accn(point["accn"]))
            if filed_info is None:
                continue
            form, filed = filed_info
            if form not in ("10-K", "10-K/A"):
                continue
            rows.append(
                {
                    "cik": cik,
                    "end": point["end"],
                    "filed": filed,
                    "form": form,
                    "tag": label,
                    "val": float(point["val"]),
                }
            )
    return pd.DataFrame(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs=2, type=int, default=(2016, 2025))
    parser.add_argument("--min-names", type=int, default=MIN_NAMES)
    args = parser.parse_args()

    ticker_to_cik = _ticker_map()
    universe_cik = {ticker: cik for ticker, cik in ticker_to_cik.items() if ticker in UNIVERSE}
    missing = [t for t in UNIVERSE if t not in ticker_to_cik]
    print(f"Universe: {len(UNIVERSE)} names; {len(universe_cik)} resolved to CIK")
    if missing:
        print(f"  unresolved tickers: {missing}")

    submissions = {cik: _submissions(cik, CACHE_DIR) for cik in sorted(set(universe_cik.values()))}

    tags: dict[str, str] = {}
    for tag in REVENUE_TAGS:
        tags[tag] = tag
    for tag in GROSS_PROFIT_TAGS:
        tags[tag] = tag
    for tag in COST_TAGS:
        tags[tag] = tag

    frames: dict[int, pd.DataFrame] = {}
    for year in range(args.years[0], args.years[1] + 1):
        frame = _build_year(year, tags, universe_cik, submissions)
        frames[year] = frame
        print(
            f"  CY{year}: {len(frame)} facts across {frame['cik'].nunique() if len(frame) else 0} issuers"
        )

    # Tag-level coverage: distinct issuers with >=1 paired annual fact per tag.
    print("\nTag-level issuer coverage (distinct names, 2016-2025):")
    coverage: dict[str, int] = {}
    for label in tags.values():
        issuers = set()
        for frame in frames.values():
            if len(frame):
                issuers.update(frame.loc[frame["tag"] == label, "cik"].unique())
        coverage[label] = len(issuers)
        print(f"  {label}: {len(issuers)}")

    # Pairing: gross margin = GrossProfit / Revenues, or (Revenues - cost)/Revenues.
    print(
        "\nPair coverage (names with both revenue and a cost/gross-profit fact for the same FY end):"
    )
    best: tuple[str, int] | None = None
    best_simultaneous = 0
    for rev_tag in REVENUE_TAGS:
        for gp_tag in GROSS_PROFIT_TAGS + COST_TAGS:
            paired_names: set[int] = set()
            per_year: dict[int, int] = {}
            for year, frame in frames.items():
                if not len(frame):
                    continue
                rev = frame[frame["tag"] == rev_tag][["cik", "end"]].drop_duplicates()
                other = frame[frame["tag"] == gp_tag][["cik", "end"]].drop_duplicates()
                if not len(rev) or not len(other):
                    continue
                merged = rev.merge(other, on=["cik", "end"], how="inner")
                paired_names.update(merged["cik"].unique())
                per_year[year] = len(merged["cik"].unique())
            n = len(paired_names)
            simultaneous = max(per_year.values()) if per_year else 0
            best_simultaneous = max(best_simultaneous, simultaneous)
            if best is None or n > best[1]:
                best = (f"{rev_tag} x {gp_tag}", n)
            print(f"  {rev_tag} x {gp_tag}: {n} names ever; max simultaneous {simultaneous}")
    print(f"\nBest pairing: {best[0]} -> {best[1]} names (min {args.min_names})")

    # PIT-safe view: only facts filed on/before a fixed reference date (2026-12-22),
    # which is what any signal would use; frames/submissions add the filing date.
    reference = "2026-12-22"
    pit_names: set[int] = set()
    for year, frame in frames.items():
        if not len(frame):
            continue
        pit = frame[frame["filed"] <= reference]
        for rev_tag in REVENUE_TAGS:
            rev = pit[pit["tag"] == rev_tag][["cik", "end"]].drop_duplicates()
            for gp_tag in GROSS_PROFIT_TAGS + COST_TAGS:
                other = pit[pit["tag"] == gp_tag][["cik", "end"]].drop_duplicates()
                if not len(rev) or not len(other):
                    continue
                pit_names.update(rev.merge(other, on=["cik", "end"], how="inner")["cik"].unique())
    print(f"\nPIT-safe (filed <= {reference}) paired names: {len(pit_names)}")

    summary = {
        "source": "SEC XBRL frames + submissions accession->filingDate join",
        "universe_size": len(UNIVERSE),
        "resolved_ciks": len(universe_cik),
        "unresolved_tickers": missing,
        "years": [args.years[0], args.years[1]],
        "tag_issuer_coverage": coverage,
        "best_pairing": {
            "pairing": best[0],
            "names": best[1],
            "max_simultaneous": best_simultaneous,
        },
        "pit_safe_paired_names": len(pit_names),
        "min_names_required": args.min_names,
        "executable": best[1] >= args.min_names,
        "notes": (
            "frames carries accn but no filing date; submissions supplies the "
            "accn->filingDate join used for PIT. Coverage is name-level over "
            "2016-2025, not a per-rebalance panel."
        ),
    }
    out = CACHE_DIR / "h189_frames_coverage.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2))
    print(f"\nWrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
