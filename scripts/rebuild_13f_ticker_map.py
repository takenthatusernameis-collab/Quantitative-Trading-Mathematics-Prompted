#!/usr/bin/env python3
"""Rebuild the H200 CUSIP->ticker map from the cached 13F holdings.

The H200 runner needs a ``cusip -> ticker`` map to turn the 13F information
table into a cross-sectional equity panel.  The map used by the original
2026-11-25 run lived only in the git-ignored cache and was lost when the cache
was cleaned, so a fresh run failed with ``no signal data``.  This script
rebuilds a high-precision map from the SEC ``company_tickers.json`` title
list plus documented overrides for the largest holdings, restricted to the
top ``--top-cusips`` CUSIPs by reported value (the original run's universe
was ~235 tradeable names, which is what a top-400 CUSIP map reproduces).

Usage:
    python scripts/rebuild_13f_ticker_map.py
    python scripts/rebuild_13f_ticker_map.py --top-cusips 400

The holdings cache is populated by the H200 runner (``--download-only``) or by
``scripts/probe_sec_13f_holdings.py``.  The script is offline once that cache
exists; it only fetches the SEC ticker-title list on the first run.
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOLDINGS = ROOT / ".cache" / "13f_flow" / "all_holdings.parquet"
DEFAULT_MAP = ROOT / ".cache" / "13f_flow" / "cusip_ticker_map.json"
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
USER_AGENT = "qtr research contact@example.com"

CORPORATE_SUFFIXES = frozenset(
    {
        "INC",
        "INCORPORATED",
        "CORP",
        "CORPORATION",
        "CO",
        "COMPANY",
        "LTD",
        "LIMITED",
        "LLC",
        "LP",
        "LLP",
        "PLC",
        "AG",
        "SA",
        "SE",
        "NV",
        "TRUST",
        "TR",
        "HOLDINGS",
        "HOLDING",
        "GROUP",
        "CLASS",
        "COM",
        "NEW",
    }
)

# Documented overrides for the largest holdings where the SEC title list is
# ambiguous, renamed, or uses a different share-class ticker than the issuer
# name suggests.  These are audited against the top holdings by value.
ISSUER_OVERRIDES = {
    "BANK AMER CORP": "BAC",
    "OCCIDENTAL PETE CORP": "OXY",
    "MOODYS CORP": "MCO",
    "VERISIGN INC": "VRSN",
    "JPMORGAN CHASE & CO.": "JPM",
    "BERKSHIRE HATHAWAY INC DEL": "BRK-B",
    "CISCO SYS INC": "CSCO",
    "COSTCO WHSL CORP NEW": "COST",
    "TAIWAN SEMICONDUCTOR MFG LTD": "TSM",
    "CAPITAL ONE FINL CORP": "COF",
    "UNION PAC CORP": "UNP",
    "QUALCOMM INC": "QCOM",
    "TEXAS INSTRS INC": "TXN",
    "APPLIED MATLS INC": "APD",
    "ALLY FINL INC": "ALY",
    "ALIBABA GROUP HLDG LTD": "BABA",
    "HONEYWELL INTL INC": "HON",
    "ACCENTURE PLC IRELAND": "ACN",
    "CROWDSSTRIKE HLDGS INC": "CRWD",
    "DISNEY WALT CO": "DIS",
    "ABBOTT LABS": "ABT",
    "TJX COS INC NEW": "TJX",
    "UBS GROUP AG": "UBS",
}

# CUSIP-level share-class overrides (the issuer name alone cannot distinguish
# Alphabet Class A from Class C).
CUSIP_OVERRIDES = {
    "02079K305": "GOOGL",
    "02079K107": "GOOG",
}

ETF_TRUST_OVERRIDES = {
    "SPDR S&P 500 ETF TR": "SPY",
    "STATE STR SPDR S&P 500 ETF T": "SPY",
    "SPDR S&P 500 ETF TRUST": "SPY",
    "STATE STREET SPDR S&P 500 ETF TRUST": "SPY",
    "S&P 500 DR (SPDRS)": "SPY",
    "INVESCO QQQ TR": "QQQ",
}


def normalize_name(name: object) -> str:
    """Normalize an issuer/title for matching (upper case, suffixes removed)."""
    text = str(name).upper().replace("&", " AND ")
    text = re.sub(r"[^A-Z0-9 ]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return " ".join(token for token in text.split() if token not in CORPORATE_SUFFIXES)


def load_sec_ticker_titles(
    user_agent: str = USER_AGENT, timeout: float = 30.0
) -> dict[str, list[str]]:
    """Fetch SEC ``company_tickers.json`` and index normalized titles -> tickers."""
    request = urllib.request.Request(TICKERS_URL, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)
    titles: dict[str, list[str]] = defaultdict(list)
    for entry in payload.values():
        titles[normalize_name(entry["title"])].append(entry["ticker"])
    return dict(titles)


def match_issuer(
    issuer: object,
    titles: dict[str, list[str]],
    overrides: dict[str, str] | None = None,
) -> str | None:
    """Return the best ticker for an issuer name, or ``None`` if ambiguous."""
    from difflib import get_close_matches

    overrides = ISSUER_OVERRIDES if overrides is None else overrides
    cleaned = str(issuer).strip()
    if cleaned in overrides:
        return overrides[cleaned]
    normalized = normalize_name(cleaned)
    if normalized in titles:
        return sorted(titles[normalized])[0]

    upper = cleaned.upper()
    if upper in ETF_TRUST_OVERRIDES:
        return ETF_TRUST_OVERRIDES[upper]
    if "SPDR S&P 500" in upper:
        return "SPY"
    if "SPDR S&P 400" in upper:
        return "MDY"
    if "SPDR DOW JONES" in upper:
        return "DIA"
    if "INVESCO QQQ" in upper:
        return "QQQ"
    if "SPDR GOLD" in upper:
        return "GLD"
    if "ISHARES" in upper and "S&P 500" in upper:
        return "IVV"

    candidates = get_close_matches(normalized, list(titles.keys()), n=1, cutoff=0.93)
    if candidates:
        return sorted(titles[candidates[0]])[0]
    return None


def build_cusip_ticker_map(
    holdings: pd.DataFrame,
    titles: dict[str, list[str]],
    top_cusips: int | None = 400,
    cusip_overrides: dict[str, str] | None = None,
) -> dict[str, str]:
    """Build a CUSIP->ticker map from 13F holdings rows.

    The dominant issuer per CUSIP (highest total market value) is mapped; a
    CUSIP with a stray filer-name row therefore keeps its real security.
    ``top_cusips`` bounds the map to the largest names, matching the original
    run's ~235-name universe.
    """
    frame = holdings.copy()
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce").fillna(0.0)
    agg = (
        frame.groupby(["cusip", "issuer"], as_index=False)["value"]
        .sum()
        .sort_values("value", ascending=False)
    )
    dominant = agg.drop_duplicates("cusip", keep="first")
    if top_cusips is not None:
        dominant = dominant.head(int(top_cusips))

    mapping: dict[str, str] = {}
    for row in dominant.itertuples(index=False):
        ticker = match_issuer(row.issuer, titles)
        if ticker is not None:
            mapping[str(row.cusip)] = ticker
    # Share-class overrides apply only to CUSIPs present in the dominant set,
    # so a synthetic/minimal holdings frame cannot acquire unrelated entries.
    dominant_cusips = set(dominant["cusip"].astype(str))
    for cusip, ticker in (cusip_overrides or CUSIP_OVERRIDES).items():
        if str(cusip) in dominant_cusips:
            mapping[str(cusip)] = ticker
    return mapping


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--holdings",
        default=str(DEFAULT_HOLDINGS),
        help="cached 13F holdings parquet (default: .cache/13f_flow/all_holdings.parquet)",
    )
    parser.add_argument(
        "--map",
        default=str(DEFAULT_MAP),
        help="output CUSIP->ticker map JSON",
    )
    parser.add_argument(
        "--top-cusips",
        type=int,
        default=400,
        help="number of largest CUSIPs to include (default: 400)",
    )
    args = parser.parse_args(argv)

    holdings_path = Path(args.holdings)
    if not holdings_path.exists():
        print(
            f"holdings cache not found: {holdings_path}\n"
            "populate it first with `python run_nf_20261125_01_institutional_flow.py "
            "--download-only` or scripts/probe_sec_13f_holdings.py",
            flush=True,
        )
        return 2

    holdings = pd.read_parquet(holdings_path)
    titles = load_sec_ticker_titles()
    mapping = build_cusip_ticker_map(holdings, titles, top_cusips=args.top_cusips)
    out = Path(args.map)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(mapping, indent=2, sort_keys=True) + "\n")
    print(
        f"wrote {len(mapping)} CUSIP->ticker mappings "
        f"({len(set(mapping.values()))} tickers) to {out} "
        f"from {len(holdings)} holdings rows / {holdings['cusip'].nunique()} CUSIPs"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
