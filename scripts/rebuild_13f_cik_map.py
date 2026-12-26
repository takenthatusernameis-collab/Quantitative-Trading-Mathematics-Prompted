"""Rebuild the 13F filer CIK map from authoritative SEC sources.

Usage
-----
    python scripts/rebuild_13f_cik_map.py

Resolves each target institutional manager name to a CIK and verifies that the
CIK's submissions index contains at least one 13F-HR/13F-HR/A filing.

Resolution order per manager:
  1. ``company_tickers.json`` (https://www.sec.gov/files/company_tickers.json),
     matching the filing entity title. This covers operating companies with a
     ticker but cannot resolve private managers, pension funds or foreign parents.
  2. SEC's EDGAR company browse feed (``browse-edgar`` Atom, ``type=13F``), which
     lists every filing entity matching the name. All candidate entities are
     collected, ranked by name similarity, and the highest-ranked candidate that
     actually files 13F is accepted -- so a subsidiary without 13F filings does
     not shadow the parent that does.

Writes a machine-readable report to ``.cache/13f/cik_map_rebuild.json`` and
prints a summary. Does NOT modify ``scripts/probe_sec_13f_holdings.py`` -- the
author copies verified CIKs into ``INSTITUTIONAL_CIKS`` by hand after review.
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
EDGAR_BROWSE_URL = "https://www.sec.gov/cgi-bin/browse-edgar"
EDGAR_ATOM_NS = {"a": "http://www.w3.org/2005/Atom"}
CORPORATE_SUFFIXES = frozenset(
    {
        "inc",
        "incorporated",
        "corp",
        "corporation",
        "co",
        "company",
        "ltd",
        "limited",
        "lp",
        "llc",
        "plc",
        "ag",
        "sa",
        "se",
        "nv",
    }
)
NAME_STOPWORDS = frozenset({"the", "and", "of", "for", "by"})
GENERIC_TOKENS = CORPORATE_SUFFIXES | frozenset({"group", "holdings"})
CACHE_DIR = Path(".cache") / "13f"
UA = "qtr research contact@example.com"
REQUEST_DELAY_S = 0.2  # SEC allows ~10 req/s; stay at 5 req/s
HttpFetcher = Callable[[str], bytes]
CountFetcher = Callable[[int], int]

TARGET_MANAGERS = [
    "Berkshire Hathaway Inc",
    "Vanguard Group Inc",
    "State Street Corp",
    "BlackRock Inc",
    "Fidelity Management & Research",
    "T. Rowe Price Associates",
    "Wellington Management Group",
    "Capital Research Global Investors",
    "Geode Capital Management",
    "Northern Trust Corp",
    "Bank of America Corp",
    "Morgan Stanley",
    "Goldman Sachs Group",
    "JPMorgan Chase & Co",
    "Wells Fargo & Company",
    "Charles Schwab Corp",
    "Invesco Ltd",
    "Franklin Resources Inc",
    "Dimensional Fund Advisors",
    "UBS Group AG",
    "Deutsche Bank AG",
    "Credit Suisse Group",
    "Barclays PLC",
    "Citigroup Inc",
    "Bank of New York Mellon",
    "State Farm Mutual Automobile Insurance",
    "TIAA",
    "MassMutual",
    "Prudential Financial",
    "MetLife Inc",
    "Allianz SE",
    "AXA SA",
    "Manulife Financial",
    "Sun Life Financial",
    "Great-West Lifeco",
    "Power Corp of Canada",
    "Fairfax Financial Holdings",
    "Brookfield Asset Management",
    "Onex Corp",
    "CPP Investments",
    "OMERS",
    "Ontario Teachers Pension Plan",
    "BCI",
    "AIMCo",
    "PSP Investments",
    "CDPQ",
    "HOOPP",
    "ATB Financial",
    "Alberta Investment Management",
    "British Columbia Investment Management",
    "Ontario Pension Board",
    "Workplace Safety Insurance Board",
    "Healthcare of Ontario Pension Plan",
    "Municipal Employees Retirement System",
    "College Retirement Equities Fund",
    "Teachers Insurance and Annuity Association",
]

# Known legal renames / abbreviations. Used only when the direct name yields no
# 13F-verified entity; the alias is still matched against EDGAR entity titles and
# every accepted CIK must file 13F. The report records which alias was used.
NAME_ALIASES: dict[str, tuple[str, ...]] = {
    "Vanguard Group Inc": ("Vanguard Advisers",),
    "Fidelity Management & Research": ("Fidelity Management", "FMR"),
    "T. Rowe Price Associates": ("T. Rowe Price", "Rowe Price"),
    "Wellington Management Group": ("Wellington",),
    "JPMorgan Chase & Co": ("JPMorgan Chase",),
    "Franklin Resources Inc": ("Franklin Templeton",),
    "Manulife Financial": ("Manulife",),
    "Great-West Lifeco": ("Canada Life",),
    "Power Corp of Canada": ("Power Corp",),
    "Brookfield Asset Management": ("Brookfield",),
    "OMERS": ("OMERS Administration",),
    "British Columbia Investment Management": ("BC Investment Management",),
    "Workplace Safety Insurance Board": ("Workplace Safety and Insurance Board",),
}


def _http_get(url: str, *, timeout: float = 30.0) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def load_tickers() -> list[dict]:
    raw = _http_get(TICKERS_URL)
    data = json.loads(raw.decode("utf-8"))
    # company_tickers.json is a dict keyed by integer index -> {cik_str, ticker, title}
    return list(data.values())


def build_title_index(tickers: list[dict]) -> dict[str, list[dict]]:
    index: dict[str, list[dict]] = {}
    for entry in tickers:
        index.setdefault(entry["title"].lower(), []).append(entry)
    return index


def resolve_cik(name: str, title_index: dict[str, list[dict]]) -> int | None:
    """Resolve a manager name to a CIK using title matching.

    Preference order:
      1. exact title match (case-insensitive)
      2. title that starts with the manager name (e.g. "BlackRock, Inc.")
      3. title containing the manager name, preferring the shortest title
         (the operating company rather than a fund/trust)
    """
    key = name.lower().replace("&", "and")
    exact = title_index.get(key)
    if exact:
        return int(exact[0]["cik_str"])

    starts: list[dict] = []
    contains: list[dict] = []
    for title, entries in title_index.items():
        if title.startswith(key):
            starts.extend(entries)
        elif key in title:
            contains.extend(entries)

    for pool in (starts, contains):
        if pool:
            pool.sort(key=lambda e: len(e["title"]))
            return int(pool[0]["cik_str"])
    return None


def _norm_name(name: str) -> str:
    text = name.lower().replace("&", "and")
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def edgar_queries(name: str) -> list[str]:
    """Return EDGAR company-search queries for a manager name, best first."""
    base = _norm_name(name)
    if not base:
        return []
    tokens = base.split()
    queries = [name.strip(), base]
    if len(tokens) > 1 and tokens[-1] in CORPORATE_SUFFIXES:
        queries.append(" ".join(tokens[:-1]))
    significant = [t for t in tokens if t not in NAME_STOPWORDS and len(t) > 1]
    for width in (2, 3):
        if len(significant) >= width:
            queries.append(" ".join(significant[:width]))
    seen: set[str] = set()
    unique: list[str] = []
    for query in queries:
        key = query.lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(query)
    return unique


def parse_edgar_feed(raw: bytes) -> list[tuple[int, str]]:
    """Extract ``(cik, entity name)`` pairs from an EDGAR Atom browse feed."""
    root = ET.fromstring(raw)
    entries: list[tuple[int, str]] = []
    for entry in root.findall("a:entry", EDGAR_ATOM_NS):
        identifier = entry.findtext("a:id", default="", namespaces=EDGAR_ATOM_NS)
        match = re.search(r"cik=(\d+)", identifier)
        if not match:
            continue
        title = entry.findtext("a:title", default="", namespaces=EDGAR_ATOM_NS) or ""
        entries.append((int(match.group(1)), title.strip()))
    return entries


def fetch_edgar_entries(query: str, *, fetch: HttpFetcher = _http_get) -> list[tuple[int, str]]:
    url = (
        f"{EDGAR_BROWSE_URL}?action=getcompany&company={urllib.parse.quote(query, safe='')}"
        "&type=13F&dateb=&owner=include&count=40&output=atom"
    )
    return parse_edgar_feed(fetch(url))


def submissions_13f_count(cik: int, *, fetch: HttpFetcher = _http_get) -> int:
    """Return the number of 13F-HR/13F-HR/A forms in a CIK's recent filings."""
    try:
        raw = fetch(SUBMISSIONS_URL.format(cik=f"{cik:010d}"))
        data = json.loads(raw.decode("utf-8"))
        forms = data.get("filings", {}).get("recent", {}).get("form", [])
    except Exception:
        return 0
    return sum(1 for form in forms if str(form).upper() in ("13F-HR", "13F-HR/A"))


def _significant_tokens(name: str) -> list[str]:
    return [
        token
        for token in _norm_name(name).split()
        if len(token) > 1 and token not in GENERIC_TOKENS and token not in NAME_STOPWORDS
    ]


def _edgar_match_rank(key: str, title: str) -> int | None:
    """Rank a candidate entity against a manager name, or None if unrelated.

    The first one or two significant tokens of the manager name must appear in
    the entity title (corporate suffixes and "group"/"holdings" are ignored).
    This rejects unrelated entities that merely filed 13F while still allowing
    the operating subsidiary that does the filing (e.g. State Farm Investment
    Management for State Farm Mutual Automobile Insurance).
    """
    key_tokens = _significant_tokens(key)
    if not key_tokens:
        return None
    required = key_tokens[:2]
    title_tokens = set(_significant_tokens(title))
    if not all(token in title_tokens for token in required):
        return None
    key_norm = _norm_name(key)
    title_norm = _norm_name(title)
    if title_norm == key_norm:
        return 0
    if title_norm.startswith(key_norm):
        return 1
    if key_norm in title_norm:
        return 2
    return 3


def resolve_cik_edgar(
    name: str,
    *,
    fetch: HttpFetcher = _http_get,
    submissions_count: CountFetcher = submissions_13f_count,
    max_candidates: int = 12,
) -> tuple[int | None, str]:
    """Resolve a manager name via EDGAR, accepting the best-ranked 13F filer."""
    candidates: list[tuple[int, str]] = []
    seen: set[int] = set()
    for query in edgar_queries(name):
        try:
            found = fetch_edgar_entries(query, fetch=fetch)
        except Exception:
            continue
        for cik, title in found:
            if cik not in seen:
                seen.add(cik)
                candidates.append((cik, title))
    if not candidates:
        return None, "no_edgar_entries"

    scored: list[tuple[int, int, str, tuple[int, str]]] = []
    for cik, title in candidates:
        rank = _edgar_match_rank(name, title)
        if rank is None:
            continue
        scored.append((rank, len(title), title, (cik, title)))
    if not scored:
        return None, "no_name_match"
    scored.sort(key=lambda item: (item[0], item[1], item[2]))
    for _, _, _, (cik, title) in scored[:max_candidates]:
        n_13f = submissions_count(cik)
        if n_13f > 0:
            return cik, f"edgar:{title} (13F={n_13f})"
    return None, "no_13f_filer_in_name_matches"


def _resolve_direct(
    name: str,
    title_index: dict[str, list[dict]],
    *,
    fetch: HttpFetcher,
    submissions_count: CountFetcher,
) -> tuple[int | None, str]:
    cik = resolve_cik(name, title_index)
    if cik is not None and submissions_count(cik) > 0:
        return cik, "company_tickers"
    edgar_cik, how = resolve_cik_edgar(name, fetch=fetch, submissions_count=submissions_count)
    if edgar_cik is not None:
        return edgar_cik, how
    if cik is not None:
        return None, f"no_13f_filer:company_tickers:{how}"
    return None, how


def resolve_manager_cik(
    name: str,
    title_index: dict[str, list[dict]],
    *,
    fetch: HttpFetcher = _http_get,
    submissions_count: CountFetcher = submissions_13f_count,
) -> tuple[int | None, str]:
    """Resolve a manager, trying known aliases when the direct name fails."""
    cik, source = _resolve_direct(
        name, title_index, fetch=fetch, submissions_count=submissions_count
    )
    if cik is not None:
        return cik, source
    for alias in NAME_ALIASES.get(name, ()):
        cik, how = resolve_cik_edgar(alias, fetch=fetch, submissions_count=submissions_count)
        if cik is not None:
            return cik, f"alias:{alias}:{how}"
    return None, f"unresolved:{source}"


def cik_has_13f(cik: int) -> tuple[bool, int]:
    """Return (submissions_ok, n_13f_filings) for one CIK."""
    cik10 = f"{cik:010d}"
    try:
        raw = _http_get(SUBMISSIONS_URL.format(cik=cik10))
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        return False, 0
    recent = data.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    n_13f = sum(1 for f in forms if str(f).upper() in ("13F-HR", "13F-HR/A"))
    return True, n_13f


def main() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tickers = load_tickers()
    title_index = build_title_index(tickers)
    submission_cache: dict[int, int] = {}

    def count(cik: int) -> int:
        if cik not in submission_cache:
            submission_cache[cik] = submissions_13f_count(cik)
            time.sleep(REQUEST_DELAY_S)
        return submission_cache[cik]

    resolved: dict[str, int] = {}
    sources: dict[str, str] = {}
    unresolved: list[dict[str, str]] = []
    for name in TARGET_MANAGERS:
        cik, source = resolve_manager_cik(name, title_index, submissions_count=count)
        if cik is not None:
            resolved[name] = cik
            sources[name] = source
        else:
            unresolved.append({"name": name, "reason": source})

    verified: dict[str, int] = {}
    failed: list[dict[str, object]] = []
    for name, cik in resolved.items():
        n_13f = submission_cache.get(cik, 0)
        if n_13f > 0:
            verified[name] = cik
            print(f"VERIFIED {name:45s} CIK {cik:010d} 13F-HR filings={n_13f} ({sources[name]})")
        else:
            failed.append(
                {
                    "name": name,
                    "cik": cik,
                    "source": sources[name],
                    "has_submissions": True,
                    "n_13f": n_13f,
                }
            )
            print(f"FAILED   {name:45s} CIK {cik:010d} n_13f={n_13f}")

    report = {
        "sources": {"company_tickers": TICKERS_URL, "edgar_browse": EDGAR_BROWSE_URL},
        "target_managers": len(TARGET_MANAGERS),
        "resolved": len(resolved),
        "unresolved": unresolved,
        "verified_13f_filers": len(verified),
        "failed_verification": failed,
        "resolved_by": sources,
        "cik_map": {name: f"{cik:010d}" for name, cik in sorted(verified.items())},
    }
    out = CACHE_DIR / "cik_map_rebuild.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"\nWrote {out}")
    print(f"Verified 13F filers: {len(verified)}/{len(TARGET_MANAGERS)}")
    print(f"Unresolved: {len(unresolved)}")


if __name__ == "__main__":
    main()
