"""Tests for ``scripts/probe_sec_13f_holdings.py``.

The script probes SEC EDGAR Form 13F-HR institutional holdings as a free
point-in-time flow source. The synthetic fixtures below exercise the parsing,
extraction, and summary logic independently of the network; one integration
test runs the probe with an injected offline download stub so the probe stays
honest as the real SEC EDGAR data evolves.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "probe_sec_13f_holdings.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("probe_sec_13f_holdings", SCRIPT)
    assert spec is not None and spec.loader is not None, f"cannot load {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------- #
# Submission index parsing
# --------------------------------------------------------------------------- #


def _synthetic_submissions_json() -> dict:
    return {
        "filings": {
            "recent": {
                "accessionNumber": [
                    "0001067983-26-000001",
                    "0001067983-25-000002",
                    "0001067983-24-000003",
                    "0001067983-23-000004",
                ],
                "form": ["13F-HR", "13F-HR/A", "10-K", "13F-HR"],
                "filingDate": ["2026-11-16", "2025-11-14", "2024-02-28", "2024-11-14"],
                "acceptanceDateTime": [
                    "2026-11-16T10:30:00.000Z",
                    "2025-11-14T14:45:00.000Z",
                    "2024-02-28T16:20:00.000Z",
                    "2024-11-14T11:15:00.000Z",
                ],
                "reportDate": ["2026-09-30", "2025-09-30", "2023-12-31", "2024-09-30"],
                "primaryDocument": [
                    "primary_doc1.html",
                    "primary_doc2.html",
                    "10k.html",
                    "primary_doc4.html",
                ],
            }
        }
    }


def test_extract_13f_filings_parses_only_13f_forms():
    module = _load_script()
    frame = module.extract_13f_filings(_synthetic_submissions_json())

    # Should only keep 13F-HR and 13F-HR/A, not 10-K
    assert len(frame) == 3
    assert list(frame["form"]) == ["13F-HR", "13F-HR/A", "13F-HR"]
    assert list(frame["report_date"]) == ["2026-09-30", "2025-09-30", "2024-09-30"]
    assert list(frame["acceptance_datetime"]) == [
        "2026-11-16T10:30:00.000Z",
        "2025-11-14T14:45:00.000Z",
        "2024-11-14T11:15:00.000Z",
    ]


def test_extract_13f_filings_empty_recent():
    module = _load_script()
    empty = {"filings": {"recent": {}}}
    frame = module.extract_13f_filings(empty)
    assert len(frame) == 0
    assert list(frame.columns) == [
        "accession_number",
        "form",
        "filing_date",
        "acceptance_datetime",
        "report_date",
        "primary_document",
    ]


# --------------------------------------------------------------------------- #
# Information table document discovery
# --------------------------------------------------------------------------- #


def test_find_information_table_document_prefers_numeric_xml():
    module = _load_script()
    documents = {
        "primary_doc.xml": "https://example.com/primary_doc.xml",
        "60471.xml": "https://example.com/60471.xml",
        "99999.xml": "https://example.com/99999.xml",
        "other.xml": "https://example.com/other.xml",
    }
    result = module.find_information_table_document(documents)
    # Should pick the first numeric-named XML (not primary_doc.xml)
    assert result == "https://example.com/60471.xml"


def test_find_information_table_document_prefers_infotable_over_other_xml():
    module = _load_script()
    documents = {
        "primary_doc.xml": "https://example.com/primary_doc.xml",
        "exhibit.xml": "https://example.com/exhibit.xml",
        "infotable.xml": "https://example.com/infotable.xml",
    }
    result = module.find_information_table_document(documents)
    assert result == "https://example.com/infotable.xml"


def test_find_information_table_document_accepts_submission_named_info_table():
    module = _load_script()
    documents = {
        "primary_doc.xml": "https://example.com/primary_doc.xml",
        "Submit_this.xml": "https://example.com/Submit_this.xml",
    }
    result = module.find_information_table_document(documents)
    assert result == "https://example.com/Submit_this.xml"


def test_find_information_table_document_returns_none_when_only_primary_doc():
    module = _load_script()
    documents = {"primary_doc.xml": "https://example.com/primary_doc.xml"}
    result = module.find_information_table_document(documents)
    assert result is None


def _fetch_with_documents(monkeypatch, module, index_items, documents, xml_by_name):
    accession = "0001067983-26-000001"
    index = {"directory": {"item": [{"name": name} for name in index_items]}}

    def fake_http_get(url, *, timeout=60.0, user_agent=None):
        if url == module.filing_index_url("0001067983", accession):
            return json.dumps(index).encode()
        for name, document_url in documents.items():
            if url == document_url:
                return xml_by_name[name].encode()
        raise AssertionError(f"unexpected URL: {url}")

    monkeypatch.setattr(module, "_http_get", fake_http_get)
    return module.fetch_13f_holdings_table("0001067983", accession)


def test_fetch_13f_holdings_table_falls_back_to_infotable_when_numeric_is_empty(monkeypatch):
    module = _load_script()
    accession = "0001067983-26-000001"
    documents = {
        name: module.filing_document_url("0001067983", accession, name)
        for name in ("primary_doc.xml", "60471.xml", "infotable.xml")
    }
    frame = _fetch_with_documents(
        monkeypatch,
        module,
        ["primary_doc.xml", "60471.xml", "infotable.xml"],
        documents,
        {"60471.xml": _stub_13f_xml(0), "infotable.xml": _stub_13f_xml(3)},
    )
    assert len(frame) == 3
    assert list(frame["cusip"]) == ["123456000", "123456001", "123456002"]


def test_fetch_13f_holdings_table_prefers_numeric_info_table(monkeypatch):
    module = _load_script()
    accession = "0001067983-26-000001"
    documents = {
        name: module.filing_document_url("0001067983", accession, name)
        for name in ("primary_doc.xml", "60471.xml", "infotable.xml")
    }
    frame = _fetch_with_documents(
        monkeypatch,
        module,
        ["primary_doc.xml", "60471.xml", "infotable.xml"],
        documents,
        {"60471.xml": _stub_13f_xml(2), "infotable.xml": _stub_13f_xml(5)},
    )
    assert len(frame) == 2


def _stub_filing_index(items: list[str]) -> dict:
    return {"directory": {"item": [{"name": name} for name in items]}}


def test_fetch_13f_holdings_unavailable_when_index_unreadable(monkeypatch):
    module = _load_script()

    def fake_http_get(url, *, timeout=60.0, user_agent=None):
        raise OSError("network down")

    monkeypatch.setattr(module, "_http_get", fake_http_get)
    frame, state = module.fetch_13f_holdings_table_with_format("0001067983", "0001067983-26-000001")

    assert frame.empty
    assert state == module.FETCH_UNAVAILABLE


def test_fetch_13f_holdings_unavailable_when_no_xml_candidate_retrievable(monkeypatch):
    module = _load_script()
    accession = "0001067983-26-000001"
    documents = {
        name: module.filing_document_url("0001067983", accession, name)
        for name in ("primary_doc.html", "12345.xml")
    }

    def fake_http_get(url, *, timeout=60.0, user_agent=None):
        if url == module.filing_index_url("0001067983", accession):
            return json.dumps(_stub_filing_index(documents)).encode()
        raise OSError("candidate unreachable")

    monkeypatch.setattr(module, "_http_get", fake_http_get)
    frame, state = module.fetch_13f_holdings_table_with_format("0001067983", accession)

    assert frame.empty
    assert state == module.FETCH_UNAVAILABLE


def test_fetch_13f_holdings_xml_unusable_when_candidate_retrieved_but_empty(monkeypatch):
    module = _load_script()
    accession = "0001067983-26-000001"
    documents = {
        name: module.filing_document_url("0001067983", accession, name)
        for name in ("primary_doc.html", "12345.xml")
    }

    def fake_http_get(url, *, timeout=60.0, user_agent=None):
        if url == module.filing_index_url("0001067983", accession):
            return json.dumps(_stub_filing_index(documents)).encode()
        if url == documents["12345.xml"]:
            return _stub_13f_xml(0).encode()
        raise AssertionError(f"unexpected URL: {url}")

    monkeypatch.setattr(module, "_http_get", fake_http_get)
    frame, state = module.fetch_13f_holdings_table_with_format("0001067983", accession)

    assert frame.empty
    assert state == module.FETCH_XML_UNUSABLE


def test_fetch_13f_holdings_text_only_when_no_xml_candidates(monkeypatch):
    module = _load_script()
    accession = "0001067983-26-000001"
    documents = {
        "primary_doc.html": module.filing_document_url("0001067983", accession, "primary_doc.html")
    }

    def fake_http_get(url, *, timeout=60.0, user_agent=None):
        if url == module.filing_index_url("0001067983", accession):
            return json.dumps(_stub_filing_index(documents)).encode()
        raise AssertionError(f"unexpected URL: {url}")

    monkeypatch.setattr(module, "_http_get", fake_http_get)
    frame, state = module.fetch_13f_holdings_table_with_format("0001067983", accession)

    assert frame.empty
    assert state == module.FETCH_TEXT_ONLY


def test_fetch_13f_holdings_holdings_state(monkeypatch):
    module = _load_script()
    accession = "0001067983-26-000001"
    documents = {
        name: module.filing_document_url("0001067983", accession, name)
        for name in ("primary_doc.html", "12345.xml")
    }

    def fake_http_get(url, *, timeout=60.0, user_agent=None):
        if url == module.filing_index_url("0001067983", accession):
            return json.dumps(_stub_filing_index(documents)).encode()
        if url == documents["12345.xml"]:
            return _stub_13f_xml(2).encode()
        raise AssertionError(f"unexpected URL: {url}")

    monkeypatch.setattr(module, "_http_get", fake_http_get)
    frame, state = module.fetch_13f_holdings_table_with_format("0001067983", accession)

    assert len(frame) == 2
    assert state == module.FETCH_HOLDINGS


# --------------------------------------------------------------------------- #
# Acceptance datetime parsing
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "value,expected",
    [
        ("2026-11-16T10:30:00.000Z", pd.Timestamp("2026-11-16 10:30:00")),
        ("2026-11-16T10:30:00Z", pd.Timestamp("2026-11-16 10:30:00")),
        (None, pd.NaT),
        ("", pd.NaT),
        ("not-a-date", pd.NaT),
    ],
)
def test_parse_acceptance_datetime(value, expected):
    module = _load_script()
    result = module.parse_acceptance_datetime(value)
    if pd.isna(expected):
        assert pd.isna(result)
    else:
        assert result == expected


# --------------------------------------------------------------------------- #
# Per-CIK coverage computation with stubbed network
# --------------------------------------------------------------------------- #


def _stub_submissions_with_filings(n_filings: int = 2) -> dict:
    return {
        "filings": {
            "recent": {
                "accessionNumber": [f"0001067983-26-{i:06d}" for i in range(1, n_filings + 1)],
                "form": ["13F-HR"] * n_filings,
                "filingDate": [f"202{6 - i}-11-15" for i in range(n_filings)],
                "acceptanceDateTime": [f"202{6 - i}-11-15T10:00:00.000Z" for i in range(n_filings)],
                "reportDate": [f"202{6 - i}-09-30" for i in range(n_filings)],
                "primaryDocument": [f"primary_doc{i}.html" for i in range(1, n_filings + 1)],
            }
        }
    }


def _stub_13f_index(has_info_table: bool = True) -> dict:
    if has_info_table:
        return {
            "directory": {
                "item": [
                    {"name": "primary_doc.html"},
                    {"name": "12345.xml"},
                ]
            }
        }
    return {"directory": {"item": [{"name": "primary_doc.html"}]}}


def _stub_13f_xml(n_positions: int = 5) -> str:
    if n_positions == 0:
        return """<?xml version="1.0" encoding="UTF-8"?>
<informationTable xmlns="http://www.sec.gov/edgar/document/thirteenf/informationtable">
</informationTable>"""
    rows = "\n".join(
        f"""<infoTable>
    <nameOfIssuer>ISSUER{i}</nameOfIssuer>
    <titleOfClass>Common Stock</titleOfClass>
    <cusip>{123456000 + i:09d}</cusip>
    <value>{1000000 + i * 100000}</value>
    <shrsOrPrnAmt>
        <sshPrnamt>{1000 + i * 100}</sshPrnamt>
        <sshPrnamtType>SH</sshPrnamtType>
    </shrsOrPrnAmt>
    <investmentDiscretion>SOLE</investmentDiscretion>
    <votingAuthority>
        <Sole>{1000 + i * 100}</Sole>
        <Shared>0</Shared>
        <None>0</None>
    </votingAuthority>
</infoTable>"""
        for i in range(n_positions)
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<informationTable xmlns="http://www.sec.gov/edgar/document/thirteenf/informationtable">
{rows}
</informationTable>"""


def test_coverage_for_cik_computes_lags_and_positions(monkeypatch):
    module = _load_script()

    def fake_cached_submissions(cik, cache_dir, fetch=True, refresh=False, retries=3):
        return _stub_submissions_with_filings(2)

    def fake_fetch_13f_holdings_table_with_format(
        cik, accession_number, user_agent=None, timeout=30.0
    ):
        # First filing has positions, second has a legacy text-only filing
        if "000001" in accession_number:
            frame = pd.DataFrame({"cusip": ["123456001", "123456002"], "value": [1000000, 2000000]})
            return frame, module.FETCH_HOLDINGS
        return pd.DataFrame(), module.FETCH_TEXT_ONLY

    monkeypatch.setattr(module, "cached_submissions", fake_cached_submissions)
    monkeypatch.setattr(
        module, "fetch_13f_holdings_table_with_format", fake_fetch_13f_holdings_table_with_format
    )

    result = module.coverage_for_cik("0001067983", "Berkshire Hathaway Inc.", fetch=False)

    assert result["cik"] == "0001067983"
    assert result["filings_downloaded"] == 2
    assert result["filings_with_positions"] == 1
    assert result["total_positions"] == 2
    assert result["quarters_covered"] == 2
    assert result["zero_position_filings"] == 1
    assert result["zero_position_filings_text_only"] == 1
    assert result["zero_position_filings_with_xml_info_table"] == 0
    # Filing lag: 2026-11-15 - 2026-09-30 = 46 days; 2025-11-15 - 2025-09-30 = 46 days
    assert result["median_filing_lag_days"] == 46.0


def test_coverage_for_cik_distinguishes_xml_zero_from_text_only(monkeypatch):
    """XML candidates that parse to zero must not be reported as text-only.

    Regression guard: a parser/content failure on an XML filing is a different
    diagnosis from a legacy SGML/text-only 13F-HR that never had an XML info
    table. The summary must count the former separately.
    """
    module = _load_script()

    def fake_cached_submissions(cik, cache_dir, fetch=True, refresh=False, retries=3):
        return _stub_submissions_with_filings(2)

    def fake_fetch_13f_holdings_table_with_format(
        cik, accession_number, user_agent=None, timeout=30.0
    ):
        # XML candidates exist but parse to zero: a parser/content problem.
        return pd.DataFrame(), module.FETCH_XML_UNUSABLE

    monkeypatch.setattr(module, "cached_submissions", fake_cached_submissions)
    monkeypatch.setattr(
        module, "fetch_13f_holdings_table_with_format", fake_fetch_13f_holdings_table_with_format
    )

    result = module.coverage_for_cik("0001067983", "Berkshire Hathaway Inc.", fetch=False)

    assert result["filings_downloaded"] == 2
    assert result["filings_with_positions"] == 0
    assert result["zero_position_filings"] == 2
    assert result["zero_position_filings_text_only"] == 0
    assert result["zero_position_filings_with_xml_info_table"] == 2


def test_coverage_for_cik_unavailable_not_counted_as_text_only(monkeypatch):
    """A filing whose XML status is unknown must not be reported as text-only.

    Regression guard: an unreadable submissions index or unreachable XML
    candidates produce ``"unavailable"`` rather than masquerading as legacy
    text-only 13F-HR filings.
    """
    module = _load_script()

    def fake_cached_submissions(cik, cache_dir, fetch=True, refresh=False, retries=3):
        return _stub_submissions_with_filings(1)

    def fake_fetch_13f_holdings_table_with_format(
        cik, accession_number, user_agent=None, timeout=30.0
    ):
        return pd.DataFrame(), module.FETCH_UNAVAILABLE

    monkeypatch.setattr(module, "cached_submissions", fake_cached_submissions)
    monkeypatch.setattr(
        module, "fetch_13f_holdings_table_with_format", fake_fetch_13f_holdings_table_with_format
    )

    result = module.coverage_for_cik("0001067983", "Berkshire Hathaway Inc.", fetch=False)

    assert result["filings_downloaded"] == 1
    assert result["filings_with_positions"] == 0
    assert result["zero_position_filings"] == 1
    assert result["zero_position_filings_text_only"] == 0
    assert result["zero_position_filings_with_xml_info_table"] == 0
    assert result["zero_position_filings_unavailable"] == 1


def test_coverage_for_cik_handles_missing_submissions(monkeypatch):
    module = _load_script()

    def fake_cached_submissions(cik, cache_dir, fetch=True, refresh=False, retries=3):
        raise FileNotFoundError("not cached")

    monkeypatch.setattr(module, "cached_submissions", fake_cached_submissions)

    result = module.coverage_for_cik("9999999999", "Unknown", fetch=False)

    assert result["cik"] == "9999999999"
    assert result["filings_downloaded"] == 0
    assert result["filings_with_positions"] == 0


def test_probe_records_bad_cik_without_crashing(monkeypatch):
    """One stale/incorrect CIK (HTTP 404) must not abort a multi-filer run.

    Regression guard: the bundled ``INSTITUTIONAL_CIKS`` map is partly stale, so
    a single non-existent submissions URL used to raise ``HTTPError`` and kill
    the whole probe. ``probe`` must record the bad CIK in ``missing_submissions``
    (with its error type in ``missing_errors``) and still report the good ones.
    """
    module = _load_script()

    def fake_coverage_for_cik(cik, name, cache_dir=None, fetch=True, refresh=False):
        if cik == "0001067983":
            # A stale/incorrect submissions URL surfaces as an HTTPError (a
            # subclass of OSError); a plain OSError represents that fetch
            # failure without HTTPError's temp-file destructor (which trips
            # ``-W error``).
            raise OSError("HTTP 404 Not Found")
        return {
            "cik": cik,
            "name": name,
            "filings_downloaded": 1,
            "filings_with_positions": 1,
            "total_positions": 3,
            "quarters_covered": 1,
            "first_report_date": "2025-09-30",
            "last_report_date": "2025-09-30",
            "first_acceptance_date": "2025-11-14",
            "last_acceptance_date": "2025-11-14",
            "median_filing_lag_days": 45.0,
            "zero_position_filings": 0,
            "zero_position_filings_text_only": 0,
            "zero_position_filings_with_xml_info_table": 0,
            "zero_position_filings_unavailable": 0,
        }

    # Keep the test hermetic: ``probe`` resolves the CIK->name map through
    # ``load_cik_name_map``, which reads the (git-ignored, relative) cache file
    # ``.cache/13f/institutional_ciks.json``. Depending on that ambient file
    # makes the test order-dependent (it raises ``FileNotFoundError`` when the
    # cache is absent). Patch the map to the bundled universe so the regression
    # guard exercises only the bad-CIK handling under test.
    monkeypatch.setattr(
        module, "load_cik_name_map", lambda *args, **kwargs: dict(module.INSTITUTIONAL_CIKS)
    )
    monkeypatch.setattr(module, "coverage_for_cik", fake_coverage_for_cik)

    # Use a CIK from the current INSTITUTIONAL_CIKS as the "good" CIK
    report = module.probe(["0001067983", "0000093751"], fetch=False)

    assert report["ciks_requested"] == 2
    assert report["ciks_with_positions"] == 1
    assert "0001067983" in report["missing_submissions"]
    assert any(
        e["cik"] == "0001067983" and e["error"] == "OSError" for e in report["missing_errors"]
    )
    # The good CIK is still reported.
    assert any(row["cik"] == "0000093751" for row in report["per_cik"])


# --------------------------------------------------------------------------- #
# Integration (offline): full main() with stubbed fetch
# --------------------------------------------------------------------------- #


def test_main_offline_integration_feasible(monkeypatch, capsys):
    module = _load_script()

    def fake_cached_submissions(cik, cache_dir, fetch=True, refresh=False, retries=3):
        return _stub_submissions_with_filings(3)

    def fake_fetch_13f_holdings_table_with_format(
        cik, accession_number, user_agent=None, timeout=30.0
    ):
        return pd.DataFrame({"cusip": ["123456001"], "value": [1000000]}), True

    monkeypatch.setattr(module, "cached_submissions", fake_cached_submissions)
    monkeypatch.setattr(
        module, "fetch_13f_holdings_table_with_format", fake_fetch_13f_holdings_table_with_format
    )

    rc = module.main(["--limit", "1", "--download-only"])
    out = capsys.readouterr().out

    assert rc["ciks_requested"] == 1
    assert rc["ciks_with_filings"] == 3
    assert "missing_submissions" not in rc or rc["missing_submissions"] == []


def test_main_offline_integration_partial_coverage(monkeypatch, capsys):
    module = _load_script()

    def fake_cached_submissions(cik, cache_dir, fetch=True, refresh=False, retries=3):
        return _stub_submissions_with_filings(2)

    def fake_fetch_13f_holdings_table_with_format(
        cik, accession_number, user_agent=None, timeout=30.0
    ):
        # Alternate: one with positions, one without (legacy text-only)
        if "000001" in accession_number:
            return pd.DataFrame({"cusip": ["123456001"]}), module.FETCH_HOLDINGS
        return pd.DataFrame(), module.FETCH_TEXT_ONLY

    monkeypatch.setattr(module, "cached_submissions", fake_cached_submissions)
    monkeypatch.setattr(
        module, "fetch_13f_holdings_table_with_format", fake_fetch_13f_holdings_table_with_format
    )

    rc = module.main(["--limit", "1"])
    out = capsys.readouterr().out

    assert rc["ciks_requested"] == 1
    assert rc["ciks_with_positions"] == 1
    # ciks_with_zero_position_filings only includes CIKs where ALL filings have zero positions.
    # This CIK has one filing with positions, so it's not in the zero-position list.
    assert rc["ciks_with_zero_position_filings"] == []
    assert rc["total_positions_extracted"] > 0
    assert rc["total_zero_position_filings_text_only"] == 1
    assert rc["total_zero_position_filings_with_xml_info_table"] == 0


# --------------------------------------------------------------------------- #
# CIK name-map cache freshness
# --------------------------------------------------------------------------- #


def test_load_cik_name_map_repairs_stale_cache(tmp_path):
    module = _load_script()
    target = tmp_path / "institutional_ciks.json"
    first_cik, first_name = next(iter(module.INSTITUTIONAL_CIKS.items()))
    other_cik, other_name = next(iter(module.INSTITUTIONAL_CIKS.items()))
    # Simulate a cache written before the current universe was reordered or
    # extended: it is missing the first CIK and carries a stale name.
    target.write_text(json.dumps({other_cik: "Stale Name"}, indent=2))

    loaded = module.load_cik_name_map(target)

    assert loaded[first_cik] == first_name
    assert loaded[other_cik] == other_name
    assert set(module.INSTITUTIONAL_CIKS) <= set(loaded)
    # The cache is repaired in place so later runs do not silently skip CIKs.
    assert json.loads(target.read_text())[first_cik] == first_name


def test_load_cik_name_map_drops_cik_removed_from_universe(tmp_path):
    module = _load_script()
    target = tmp_path / "institutional_ciks.json"
    stale_cik, stale_name = "0001003283", "BlackRock Inc"
    target.write_text(json.dumps({**module.INSTITUTIONAL_CIKS, stale_cik: stale_name}, indent=2))

    loaded = module.load_cik_name_map(target)

    assert loaded == dict(module.INSTITUTIONAL_CIKS)
    assert stale_cik not in loaded
    assert stale_cik not in json.loads(target.read_text())


# --------------------------------------------------------------------------- #
# CIK normalization and User-Agent
# --------------------------------------------------------------------------- #


def test_fetch_13f_holdings_forwards_custom_user_agent(monkeypatch):
    module = _load_script()
    captured: dict[str, str | None] = {}

    def fake_http_get(url, *, timeout=30.0, user_agent=None):
        captured["user_agent"] = user_agent
        if url.endswith("index.json"):
            return json.dumps({"directory": {"item": [{"name": "infotable.xml"}]}}).encode("utf-8")
        return _stub_13f_xml(2).encode("utf-8")

    monkeypatch.setattr(module, "_http_get", fake_http_get)
    frame, state = module.fetch_13f_holdings_table_with_format(
        "0001067983",
        "0001067983-26-000001",
        user_agent="custom-agent/1.0",
    )

    assert state == module.FETCH_HOLDINGS
    assert len(frame) == 2
    assert captured["user_agent"] == "custom-agent/1.0"


def test_http_get_defaults_to_project_user_agent(monkeypatch):
    module = _load_script()
    captured: dict[str, str] = {}

    class FakeResponse:
        def read(self):
            return b"ok"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(request, timeout=None):
        captured["user_agent"] = request.get_header("User-agent")
        return FakeResponse()

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(module, "_default_user_agent", lambda: "default-agent/9.9")

    assert module._http_get("https://example.com/x", user_agent=None) == b"ok"
    assert captured["user_agent"] == "default-agent/9.9"


def _fake_http_error(module, code: int, retry_after: str | None = None):
    headers = {"Retry-After": retry_after} if retry_after is not None else {}

    class FakeHTTPError(module.urllib.error.HTTPError):
        def __init__(self):
            self.code = code
            self.msg = "HTTP Error"
            self.hdrs = headers
            self.filename = "https://example.com/test"
            self.fp = None

    return FakeHTTPError()


def test_http_get_retries_rate_limited_response(monkeypatch):
    module = _load_script()
    calls: list[str] = []

    class FakeResponse:
        def read(self):
            return b"ok"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(request, timeout=None):
        calls.append(request.full_url)
        if len(calls) == 1:
            raise _fake_http_error(module, 429, "0")
        return FakeResponse()

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(module, "_throttle_request", lambda: None)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)

    assert module._http_get("https://example.com/rate-limited") == b"ok"
    assert len(calls) == 2


def test_http_get_does_not_retry_client_errors(monkeypatch):
    module = _load_script()
    calls: list[str] = []

    def fake_urlopen(request, timeout=None):
        calls.append(request.full_url)
        raise _fake_http_error(module, 404)

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(module, "_throttle_request", lambda: None)

    with pytest.raises(module.urllib.error.HTTPError) as excinfo:
        module._http_get("https://example.com/missing")

    assert excinfo.value.code == 404
    assert len(calls) == 1


def test_http_get_gives_up_after_bounded_rate_limit_retries(monkeypatch):
    module = _load_script()
    calls: list[str] = []

    def fake_urlopen(request, timeout=None):
        calls.append(request.full_url)
        raise _fake_http_error(module, 429, "0")

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(module, "_throttle_request", lambda: None)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)

    with pytest.raises(module.urllib.error.HTTPError) as excinfo:
        module._http_get("https://example.com/always-limited")

    assert excinfo.value.code == 429
    assert len(calls) == module._EDGAR_MAX_RETRIES + 1


def test_http_get_throttles_requests(monkeypatch):
    module = _load_script()
    clock = [1000.0]
    sleeps: list[float] = []

    class FakeResponse:
        def read(self):
            return b"ok"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(request, timeout=None):
        return FakeResponse()

    def fake_sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(module.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(module.time, "sleep", fake_sleep)
    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    module._last_request_at = 0.0

    assert module._http_get("https://example.com/one") == b"ok"
    assert module._http_get("https://example.com/two") == b"ok"

    assert sleeps == [pytest.approx(module._EDGAR_MIN_REQUEST_INTERVAL)]
    assert clock[0] == pytest.approx(1000.0 + module._EDGAR_MIN_REQUEST_INTERVAL)


def test_normalize_cik_handles_various_formats():
    module = _load_script()
    # The normalize_cik is imported from qtr.data.insider
    from qtr.data.insider import normalize_cik

    assert normalize_cik("0001067983") == "0001067983"
    assert normalize_cik("1067983") == "0001067983"
    assert normalize_cik(1067983) == "0001067983"


def test_user_agent_returns_string():
    module = _load_script()
    from qtr.data.insider import user_agent

    ua = user_agent()
    assert isinstance(ua, str)
    assert len(ua) > 0
    # The default user agent includes the project name
    assert "qtr" in ua.lower()


def test_blackrock_cik_maps_to_current_filer():
    module = _load_script()
    assert "0002012383" in module.INSTITUTIONAL_CIKS
    assert module.INSTITUTIONAL_CIKS["0002012383"] == "BlackRock Inc"
    assert "0001003283" not in module.INSTITUTIONAL_CIKS
