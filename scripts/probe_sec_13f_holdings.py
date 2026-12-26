"""Probe SEC Form 13F institutional holdings as a free point-in-time flow source.

Purpose
-------
The family register classifies "institutional flow / herding" mechanisms as
data-blocked because the free pipeline only serves prices (yfinance) and
Form 4 insider data. The SEC EDGAR system serves Form 13F-HR filings
(institutional holdings reports) with ``acceptanceDateTime`` -- the moment the
filing became public -- making it a *point-in-time* source for institutional
position changes. Every 13F-HR carries the quarter-end report date and the
filing acceptance date (typically ~45 days after quarter-end).

This script is a pure availability probe: it downloads (and caches) the
submissions index for a fixed universe of major institutional 13F filers,
extracts 13F-HR/13F-HR/A filings, fetches the information table from each
filing's primary document, and reports per-filer coverage (quarters with
holdings, filing lags, number of positions reported).

Tag portability is *not* universal. A 13F-HR filing can exist for a CIK while
the information table parsing yields few or zero positions: the filer may have
no equity holdings, or the XML structure may vary. The summary therefore
separates "filing downloaded" from "positions extracted" and lists the
zero-position symbols. Legacy SGML/text-only filings (no XML information
table) also yield zero positions; the summary counts them separately from XML
filings that parsed to zero, so a genuine parse failure stays visible instead
of looking like a genuine zero holding.

Nothing here is a strategy: no returns are read, no backtest runs, no existing
artifact is touched. The probe writes only its own cache (``.cache/13f``,
git-ignored) and prints a JSON summary. Sources probed by name:
``data.sec.gov/submissions/CIK##########.json`` (filings index + acceptance
dates) and ``www.sec.gov/Archives/edgar/data/{cik}/{accession}/{document}``
(13F-HR XML). SEC requires a descriptive User-Agent; set ``QTR_SEC_USER_AGENT``
to override the default.

Usage
-----
    python scripts/probe_sec_13f_holdings.py --download-only
    python scripts/probe_sec_13f_holdings.py --symbols 0001067983 0000886982  # BRK, BRK.B (example CIKs)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

try:
    from qtr.data.insider import normalize_cik
    from qtr.data.insider import user_agent as _default_user_agent
except ImportError:  # allow `python scripts/...` with no editable install
    sys.path.insert(0, str(ROOT / "src"))
    from qtr.data.insider import normalize_cik
    from qtr.data.insider import user_agent as _default_user_agent

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
ARCHIVE_HOST = "https://www.sec.gov"
CACHE_DIR = Path(".cache") / "13f"

# Information-table fetch outcomes. A boolean cannot express the difference
# between "the filing has no XML info table" and "we could not tell", and the
# probe's whole point is to keep those diagnoses apart.
FETCH_HOLDINGS = "holdings"
FETCH_XML_UNUSABLE = "xml_unusable"
FETCH_TEXT_ONLY = "text_only"
FETCH_UNAVAILABLE = "unavailable"

# Major institutional 13F filers (CIKs) - curated universe for reproducibility.
# Rebuilt 2026-12-26 by scripts/rebuild_13f_cik_map.py: every CIK is resolved
# from SEC company_tickers.json and/or the EDGAR company browse feed, verified
# to return HTTP 200 with >=1 13F-HR/13F-HR/A filing, and matched to its manager
# name (corporate suffixes/generic tokens ignored; documented aliases for known
# legal renames). 38 of 56 target managers verified; the other 18 (mostly
# Canadian pension plans and foreign parents) returned no EDGAR 13F entity and
# are omitted rather than kept stale. Survivorship bias acknowledged: firms that
# ceased filing or were acquired are absent.
INSTITUTIONAL_CIKS = {
    "0000038777": "Franklin Resources Inc",
    "0000070858": "Bank of America Corp",
    "0000072971": "Wells Fargo & Company",
    "0000073124": "Northern Trust Corp",
    "0000093751": "State Street Corp",
    "0000312069": "Barclays PLC",
    "0000315066": "Fidelity Management & Research",
    "0000354204": "Dimensional Fund Advisors",
    "0000729056": "State Farm Mutual Automobile Insurance",
    "0000801166": "Power Corp of Canada",
    "0000831001": "Citigroup Inc",
    "0000886982": "Goldman Sachs Group",
    "0000895421": "Morgan Stanley",
    "0000898427": "AXA SA",
    "0000914208": "Invesco Ltd",
    "0000915191": "Fairfax Financial Holdings",
    "0000948046": "Deutsche Bank AG",
    "0001001085": "Brookfield Asset Management",
    "0001003283": "BlackRock Inc",
    "0001034182": "Manulife Financial",
    "0001067983": "Berkshire Hathaway Inc",
    "0001097187": "Great-West Lifeco",
    "0001097362": "Sun Life Financial",
    "0001099219": "MetLife Inc",
    "0001103653": "MassMutual",
    "0001127508": "Allianz SE",
    "0001137774": "Prudential Financial",
    "0001214717": "Geode Capital Management",
    "0001321482": "Credit Suisse Group",
    "0001389273": "Onex Corp",
    "0001390777": "Bank of New York Mellon",
    "0001422848": "Capital Research Global Investors",
    "0001463559": "Alberta Investment Management",
    "0001463807": "Charles Schwab Corp",
    "0001577928": "BCI",
    "0001610520": "UBS Group AG",
    "0001711615": "TIAA",
    "0002134013": "Wellington Management Group",
}

# Keep only unique CIKs
UNIQUE_CIKS = list(dict.fromkeys(INSTITUTIONAL_CIKS.keys()))


def cache_dir_for(cache_dir: Path | str | None = None) -> Path:
    return Path(cache_dir) if cache_dir is not None else CACHE_DIR


def submissions_url(cik: str | int) -> str:
    return SUBMISSIONS_URL.format(cik=normalize_cik(cik))


def filing_index_url(cik: str | int, accession_number: str) -> str:
    accession = accession_number.replace("-", "")
    return f"{ARCHIVE_HOST}/Archives/edgar/data/{int(normalize_cik(cik))}/{accession}/index.json"


def filing_document_url(cik: str | int, accession_number: str, document: str) -> str:
    accession = accession_number.replace("-", "")
    return f"{ARCHIVE_HOST}/Archives/edgar/data/{int(normalize_cik(cik))}/{accession}/{document}"


# EDGAR allows 10 requests/second; stay just under that ceiling and retry
# rate-limited responses with bounded backoff instead of aborting a large
# multi-filer probe.
_EDGAR_MIN_REQUEST_INTERVAL = 0.12
_EDGAR_MAX_RETRIES = 3
_EDGAR_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
_rate_lock = threading.Lock()
_last_request_at = 0.0


def _throttle_request() -> None:
    """Wait until the previous request is at least the minimum interval old."""
    global _last_request_at
    with _rate_lock:
        elapsed = time.monotonic() - _last_request_at
        if elapsed < _EDGAR_MIN_REQUEST_INTERVAL:
            time.sleep(_EDGAR_MIN_REQUEST_INTERVAL - elapsed)
        _last_request_at = time.monotonic()


def _retry_delay(attempt: int, retry_after: str | None) -> float:
    if retry_after is not None:
        try:
            return max(0.0, min(30.0, float(retry_after)))
        except ValueError:
            pass
    return min(30.0, 0.5 * (2**attempt))


def _http_get(url: str, *, timeout: float = 60.0, user_agent: str | None = None) -> bytes:
    """GET ``url`` under the EDGAR request-rate limit with bounded retries.

    Rate-limited (429) and transient server errors (500/502/503/504) are
    retried up to ``_EDGAR_MAX_RETRIES`` times, honoring a numeric
    ``Retry-After`` when present. Other HTTP errors and exhausted retries
    propagate to the caller.
    """
    last_error: Exception | None = None
    for attempt in range(_EDGAR_MAX_RETRIES + 1):
        _throttle_request()
        request = urllib.request.Request(
            url, headers={"User-Agent": user_agent or _default_user_agent()}
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            last_error = error
            if error.code not in _EDGAR_RETRY_STATUSES or attempt == _EDGAR_MAX_RETRIES:
                raise
            retry_after = error.headers.get("Retry-After") if error.headers else None
            time.sleep(_retry_delay(attempt, retry_after))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            last_error = error
            if attempt == _EDGAR_MAX_RETRIES:
                raise
            time.sleep(_retry_delay(attempt, None))
    assert last_error is not None
    raise last_error


def load_cik_name_map(
    path: Path | str | None = None, *, fetch: bool = True, refresh: bool = False
) -> dict[str, str]:
    """CIK -> name mapping from our fixed universe (cached for consistency).

    ``INSTITUTIONAL_CIKS`` is the source of truth. A stale cache (for example
    one written before a CIK was added or renamed) must not silently drop
    filers, so any current universe entry missing or differing from the cache
    is written back.
    """
    target = Path(path) if path is not None else cache_dir_for() / "institutional_ciks.json"
    universe = dict(INSTITUTIONAL_CIKS)
    if refresh or not target.exists():
        if not fetch:
            raise FileNotFoundError(f"CIK map not cached at {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(universe, indent=2))
        return universe
    cached = json.loads(target.read_text())
    if any(cached.get(cik) != name for cik, name in universe.items()):
        merged = {**universe, **{k: v for k, v in cached.items() if k not in universe}}
        target.write_text(json.dumps(merged, indent=2))
        return merged
    return dict(cached)


def cached_submissions(
    cik: str | int,
    cache_dir: Path | str | None = None,
    *,
    fetch: bool = True,
    refresh: bool = False,
    retries: int = 3,
) -> dict:
    """Return the submissions JSON for one CIK, caching the raw bytes."""
    directory = cache_dir_for(cache_dir)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"CIK{normalize_cik(cik)}_submissions.json"
    if refresh or not target.exists():
        if not fetch:
            raise FileNotFoundError(f"submissions not cached at {target}")
        last_error: Exception | None = None
        for attempt in range(retries):
            try:
                target.write_bytes(_http_get(submissions_url(cik)))
                last_error = None
                break
            except Exception as error:
                last_error = error
                time.sleep(2.0 * (attempt + 1))
        if last_error is not None:
            raise last_error
    return json.loads(target.read_text())


def extract_13f_filings(submissions: dict) -> pd.DataFrame:
    """Extract 13F-HR and 13F-HR/A filings from submissions JSON."""
    recent = submissions.get("filings", {}).get("recent", {})
    accession_numbers = recent.get("accessionNumber", [])
    if not isinstance(accession_numbers, list) or not accession_numbers:
        return pd.DataFrame(
            columns=[
                "accession_number",
                "form",
                "filing_date",
                "acceptance_datetime",
                "report_date",
                "primary_document",
            ]
        )

    count = len(accession_numbers)
    forms = recent.get("form", [""] * count)
    filing_dates = recent.get("filingDate", [""] * count)
    acceptance_datetimes = recent.get("acceptanceDateTime", [""] * count)
    report_dates = recent.get("reportDate", [""] * count)
    primary_documents = recent.get("primaryDocument", [""] * count)

    rows = []
    for i in range(count):
        form = str(forms[i]).upper() if i < len(forms) else ""
        if form not in ("13F-HR", "13F-HR/A"):
            continue
        rows.append(
            {
                "accession_number": accession_numbers[i],
                "form": form,
                "filing_date": filing_dates[i] if i < len(filing_dates) else "",
                "acceptance_datetime": acceptance_datetimes[i]
                if i < len(acceptance_datetimes)
                else "",
                "report_date": report_dates[i] if i < len(report_dates) else "",
                "primary_document": primary_documents[i] if i < len(primary_documents) else "",
            }
        )
    return pd.DataFrame(rows)


def information_table_candidates(documents: dict[str, str]) -> list[str]:
    """Return 13F information-table XML URLs in discovery preference order.

    Filers name the information table differently: a numeric accession suffix
    (e.g. ``60471.xml``), ``infotable.xml``, ``form13fInfoTable.xml``,
    ``XML_Infotable.xml``, or a submission filename such as
    ``Submit_this.xml``. ``primary_doc.xml`` is the cover page and is excluded;
    the remaining XML candidates are validated by content in the fetch path.
    """

    def preference(name: str) -> tuple[int, str]:
        lower = name.lower()
        if name[:-4].isdigit():
            return (0, lower)
        if "infotable" in lower:
            return (1, lower)
        if "13f" in lower and "info" in lower:
            return (2, lower)
        return (3, lower)

    xml_documents = [
        (name, url)
        for name, url in documents.items()
        if name.lower().endswith(".xml") and name != "primary_doc.xml"
    ]
    return [url for _, url in sorted(xml_documents, key=lambda item: preference(item[0]))]


def find_information_table_document(documents: dict[str, str]) -> str | None:
    """Return the highest-priority information-table candidate URL, if any."""
    candidates = information_table_candidates(documents)
    return candidates[0] if candidates else None


def _parse_info_table(root: ET.Element) -> list[dict[str, str]]:
    """Parse ``<infoTable>`` elements from a 13F information-table XML document."""
    ns = "{*}"
    holdings: list[dict[str, str]] = []
    for info_table in root.findall(f".//{ns}infoTable"):
        holding: dict[str, str] = {}
        for child in info_table:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "shrsOrPrnAmt":
                for subchild in child:
                    subtag = subchild.tag.rsplit("}", 1)[-1]
                    holding[subtag] = subchild.text or ""
            elif tag == "votingAuthority":
                for subchild in child:
                    subtag = subchild.tag.rsplit("}", 1)[-1]
                    holding[subtag] = subchild.text or ""
            else:
                holding[tag] = child.text or ""
        if holding:
            holdings.append(holding)
    return holdings


def _load_filing_documents(
    cik: str | int,
    accession_number: str,
    *,
    timeout: float = 30.0,
    user_agent: str | None = None,
) -> tuple[dict[str, str], list[str]] | None:
    """Return the filing's document map and its XML information-table candidates.

    Returns ``None`` when the filing index cannot be read, and an empty candidate
    list when the filing has no XML information-table document (for example a
    legacy SGML/text-only 13F-HR).
    """
    index_url = filing_index_url(cik, accession_number)
    try:
        index = json.loads(
            _http_get(index_url, timeout=timeout, user_agent=user_agent).decode("utf-8")
        )
    except Exception:
        return None

    items = index.get("directory", {}).get("item", [])
    if not isinstance(items, list):
        return None

    documents = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str) or not name:
            continue
        documents[name] = filing_document_url(cik, accession_number, name)

    return documents, information_table_candidates(documents)


def fetch_13f_holdings_table_with_format(
    cik: str | int,
    accession_number: str,
    *,
    user_agent: str | None = None,
    timeout: float = 30.0,
) -> tuple[pd.DataFrame, bool]:
    """Fetch the information table and report the filing's XML state.

    Returns ``(frame, xml_state)`` where ``xml_state`` is one of:

    ``"holdings"``
        A parsed information table yielded positions.
    ``"xml_unusable"``
        The filing declares XML information-table candidates and at least one
        was retrieved, but none yielded positions (wrong document, XML parse
        error, or a genuinely empty table). This is a parser/content problem,
        not a legacy text-only filing.
    ``"text_only"``
        The filing index was readable and declares no XML information-table
        document (a legacy SGML/text-only 13F-HR).
    ``"unavailable"``
        The filing index could not be read, or no XML candidate could be
        retrieved (network/access failure). The filing's XML status is unknown
        and must not be reported as text-only.

    ``user_agent``
        Overrides the default project User-Agent used for the filing-index and
        information-table requests. The default remains
        :func:`qtr.data.insider.user_agent`.
    """
    loaded = _load_filing_documents(cik, accession_number, timeout=timeout, user_agent=user_agent)
    if loaded is None:
        return pd.DataFrame(), FETCH_UNAVAILABLE
    documents, candidates = loaded
    if not candidates:
        return pd.DataFrame(), FETCH_TEXT_ONLY

    retrieved = 0
    for info_table_url in candidates:
        try:
            xml_text = _http_get(info_table_url, timeout=timeout, user_agent=user_agent).decode(
                "utf-8"
            )
        except Exception:
            continue
        retrieved += 1
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError:
            continue

        holdings = _parse_info_table(root)
        if not holdings:
            continue

        df = pd.DataFrame(holdings)
        # Standardize column names
        df.columns = [c.lower() for c in df.columns]
        df["cik"] = normalize_cik(cik)
        df["accession_number"] = accession_number
        return df, FETCH_HOLDINGS

    if retrieved:
        return pd.DataFrame(), FETCH_XML_UNUSABLE
    return pd.DataFrame(), FETCH_UNAVAILABLE


def fetch_13f_holdings_table(
    cik: str | int,
    accession_number: str,
    *,
    user_agent: str | None = None,
    timeout: float = 30.0,
) -> pd.DataFrame:
    """Fetch and parse the 13F-HR information table from the filing.

    First fetches the filing index to find the information-table XML documents,
    then tries them in discovery preference order and returns the first document
    that yields holdings. Filers use varying names for the information table
    (``60471.xml``, ``infotable.xml``, ``form13fInfoTable.xml``,
    ``XML_Infotable.xml``, ``Submit_this.xml``), so a single filename rule is
    not sufficient. See :func:`fetch_13f_holdings_table_with_format` for the
    XML-availability flag and the ``user_agent`` override.
    """
    return fetch_13f_holdings_table_with_format(
        cik, accession_number, user_agent=user_agent, timeout=timeout
    )[0]


def parse_acceptance_datetime(value: object) -> pd.Timestamp:
    if value is None or value == "" or pd.isna(value):
        return pd.NaT
    stamp = pd.to_datetime(value, errors="coerce", utc=True)
    if pd.isna(stamp):
        return pd.NaT
    return stamp.tz_localize(None)


def coverage_for_cik(
    cik: str,
    name: str,
    cache_dir: Path | str | None = None,
    *,
    fetch: bool = True,
    refresh: bool = False,
) -> dict:
    """Compute 13F coverage statistics for one institutional CIK."""
    try:
        submissions = cached_submissions(cik, cache_dir, fetch=fetch, refresh=refresh)
    except FileNotFoundError:
        return {
            "cik": cik,
            "name": name,
            "filings_downloaded": 0,
            "filings_with_positions": 0,
            "total_positions": 0,
            "quarters_covered": 0,
            "first_report_date": "",
            "last_report_date": "",
            "first_acceptance_date": "",
            "last_acceptance_date": "",
            "median_filing_lag_days": None,
            "zero_position_filings": 0,
            "zero_position_filings_text_only": 0,
            "zero_position_filings_with_xml_info_table": 0,
            "zero_position_filings_unavailable": 0,
        }

    filings = extract_13f_filings(submissions)
    if len(filings) == 0:
        return {
            "cik": cik,
            "name": name,
            "filings_downloaded": 0,
            "filings_with_positions": 0,
            "total_positions": 0,
            "quarters_covered": 0,
            "first_report_date": "",
            "last_report_date": "",
            "first_acceptance_date": "",
            "last_acceptance_date": "",
            "median_filing_lag_days": None,
            "zero_position_filings": 0,
            "zero_position_filings_text_only": 0,
            "zero_position_filings_with_xml_info_table": 0,
            "zero_position_filings_unavailable": 0,
        }

    filings["acceptance_dt"] = filings["acceptance_datetime"].apply(parse_acceptance_datetime)
    filings["report_dt"] = pd.to_datetime(filings["report_date"], errors="coerce")

    filings_with_positions = 0
    total_positions = 0
    zero_position_filings = 0
    zero_position_filings_text_only = 0
    zero_position_filings_with_xml_info_table = 0
    zero_position_filings_unavailable = 0
    filing_lags = []

    for row in filings.itertuples(index=False):
        holdings, xml_state = fetch_13f_holdings_table_with_format(
            cik,
            row.accession_number,
        )
        n_positions = len(holdings)
        total_positions += n_positions
        if n_positions > 0:
            filings_with_positions += 1
        else:
            zero_position_filings += 1
            if xml_state == FETCH_TEXT_ONLY:
                zero_position_filings_text_only += 1
            elif xml_state == FETCH_XML_UNUSABLE:
                zero_position_filings_with_xml_info_table += 1
            else:
                zero_position_filings_unavailable += 1
        # Filing lag = acceptance - report_date
        if pd.notna(row.acceptance_dt) and pd.notna(row.report_dt):
            lag = (row.acceptance_dt - row.report_dt).days
            if lag >= 0:
                filing_lags.append(lag)

    report_dates_valid = filings["report_dt"].dropna()
    acceptance_dates_valid = filings["acceptance_dt"].dropna()

    return {
        "cik": cik,
        "name": name,
        "filings_downloaded": int(len(filings)),
        "filings_with_positions": filings_with_positions,
        "total_positions": int(total_positions),
        "quarters_covered": int(report_dates_valid.nunique()),
        "first_report_date": str(report_dates_valid.min().date())
        if len(report_dates_valid)
        else "",
        "last_report_date": str(report_dates_valid.max().date()) if len(report_dates_valid) else "",
        "first_acceptance_date": str(acceptance_dates_valid.min().date())
        if len(acceptance_dates_valid)
        else "",
        "last_acceptance_date": str(acceptance_dates_valid.max().date())
        if len(acceptance_dates_valid)
        else "",
        "median_filing_lag_days": float(pd.Series(filing_lags).median()) if filing_lags else None,
        "zero_position_filings": zero_position_filings,
        "zero_position_filings_text_only": zero_position_filings_text_only,
        "zero_position_filings_with_xml_info_table": (zero_position_filings_with_xml_info_table),
        "zero_position_filings_unavailable": zero_position_filings_unavailable,
    }


def probe(
    ciks: list[str] | tuple[str, ...] | None = None,
    cache_dir: Path | str | None = None,
    *,
    fetch: bool = True,
    refresh: bool = False,
) -> dict:
    """Download (or reuse) submissions for ``ciks`` and report 13F coverage."""
    cik_list = list(ciks if ciks is not None else UNIQUE_CIKS)
    cik_name_map = load_cik_name_map(
        cache_dir_for(cache_dir) / "institutional_ciks.json", fetch=fetch
    )

    rows = []
    missing: list[str] = []
    errors: list[dict[str, str]] = []
    for cik in cik_list:
        name = cik_name_map.get(cik, "")
        if not name:
            missing.append(cik)
            continue
        try:
            row = coverage_for_cik(cik, name, cache_dir, fetch=fetch, refresh=refresh)
        except FileNotFoundError:
            missing.append(cik)
            continue
        except Exception as error:  # noqa: BLE001 - availability probe: one bad
            # CIK (e.g. HTTP 404 on a stale/incorrect submissions URL) must not
            # abort the whole multi-filer run; record it and continue.
            missing.append(cik)
            errors.append({"cik": cik, "error": type(error).__name__})
            continue
        rows.append(row)

    frame = pd.DataFrame(rows)
    usable = frame[frame["filings_with_positions"] >= 1] if len(frame) else frame
    zero_positions = [row["cik"] for row in rows if row["filings_with_positions"] == 0]

    return {
        "source": "SEC EDGAR Form 13F-HR",
        "submissions_url_template": SUBMISSIONS_URL,
        "archive_host": ARCHIVE_HOST,
        "pit_field": "acceptanceDateTime (filing acceptance timestamp per 13F-HR)",
        "ciks_requested": len(cik_list),
        "ciks_with_filings": int(frame["filings_downloaded"].sum()) if len(frame) else 0,
        "ciks_with_positions": int(len(usable)),
        "ciks_with_zero_position_filings": zero_positions,
        "missing_submissions": missing,
        "missing_errors": errors,
        "median_filing_lag_days": float(usable["median_filing_lag_days"].median())
        if len(usable) and usable["median_filing_lag_days"].notna().any()
        else None,
        "first_acceptance_date": str(usable["first_acceptance_date"].min()) if len(usable) else "",
        "last_acceptance_date": str(usable["last_acceptance_date"].max()) if len(usable) else "",
        "total_filings_downloaded": int(frame["filings_downloaded"].sum()) if len(frame) else 0,
        "total_filings_with_positions": int(frame["filings_with_positions"].sum())
        if len(frame)
        else 0,
        "total_positions_extracted": int(frame["total_positions"].sum()) if len(frame) else 0,
        "total_zero_position_filings_text_only": int(frame["zero_position_filings_text_only"].sum())
        if len(frame)
        else 0,
        "total_zero_position_filings_with_xml_info_table": int(
            frame["zero_position_filings_with_xml_info_table"].sum()
        )
        if len(frame)
        else 0,
        "total_zero_position_filings_unavailable": int(
            frame["zero_position_filings_unavailable"].sum()
        )
        if len(frame)
        else 0,
        "per_cik": rows,
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ciks", nargs="*", default=None, help="subset of CIKs to probe")
    parser.add_argument("--limit", type=int, default=None, help="probe only the first N CIKs")
    parser.add_argument("--cache-dir", default=None)
    parser.add_argument("--refresh", action="store_true", help="re-download cached submissions")
    parser.add_argument("--download-only", action="store_true", help="populate the cache and exit")
    parser.add_argument("--out", default=None, help="write the JSON report here")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict:
    args = _parse_args(argv)
    ciks = list(args.ciks) if args.ciks else list(UNIQUE_CIKS)
    if args.limit is not None:
        ciks = ciks[: args.limit]
    report = probe(ciks, args.cache_dir, refresh=args.refresh)
    if args.download_only:
        report = {
            key: report[key]
            for key in ("ciks_requested", "ciks_with_filings", "missing_submissions")
        }
    text = json.dumps(report, indent=2)
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text + "\n")
    print(text)
    return report


if __name__ == "__main__":
    main()
