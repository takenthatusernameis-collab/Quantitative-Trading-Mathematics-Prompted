from __future__ import annotations

import importlib.util
import json
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "rebuild_13f_cik_map", ROOT / "scripts" / "rebuild_13f_cik_map.py"
)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def test_build_title_index_groups_by_lowercase_title():
    tickers = [
        {"cik_str": "1", "ticker": "BRK", "title": "Berkshire Hathaway Inc"},
        {"cik_str": "2", "ticker": "BRK", "title": "Berkshire Hathaway Inc"},
        {"cik_str": "3", "ticker": "UBS", "title": "UBS Group AG"},
    ]
    index = mod.build_title_index(tickers)
    assert set(index) == {"berkshire hathaway inc", "ubs group ag"}
    assert len(index["berkshire hathaway inc"]) == 2


def test_resolve_cik_exact_match():
    tickers = [{"cik_str": "1067983", "ticker": "BRK", "title": "Berkshire Hathaway Inc"}]
    index = mod.build_title_index(tickers)
    assert mod.resolve_cik("Berkshire Hathaway Inc", index) == 1067983


def test_resolve_cik_ampersand_normalised():
    tickers = [{"cik_str": "7", "ticker": "FMR", "title": "Fidelity Management and Research"}]
    index = mod.build_title_index(tickers)
    assert mod.resolve_cik("Fidelity Management & Research", index) == 7


def test_resolve_cik_starts_with_and_prefers_shortest():
    tickers = [
        {"cik_str": "10", "ticker": "BLK", "title": "BlackRock Inc"},
        {"cik_str": "11", "ticker": "BLK", "title": "BlackRock Inc Fund Advisors"},
    ]
    index = mod.build_title_index(tickers)
    # Exact "blackrock inc" wins.
    assert mod.resolve_cik("BlackRock Inc", index) == 10
    # A longer name falls back to the shortest title that contains it.
    tickers2 = [
        {"cik_str": "20", "ticker": "WPG", "title": "Wellington Management Group"},
        {"cik_str": "21", "ticker": "WPG", "title": "Wellington Management Group Fund"},
    ]
    index2 = mod.build_title_index(tickers2)
    assert mod.resolve_cik("Wellington Management", index2) == 20


def test_resolve_cik_unresolved_returns_none():
    index = mod.build_title_index([{"cik_str": "1", "ticker": "X", "title": "Acme"}])
    assert mod.resolve_cik("Nonexistent Manager", index) is None


def test_target_managers_is_nonempty_and_unique():
    assert len(mod.TARGET_MANAGERS) > 0
    assert len(set(mod.TARGET_MANAGERS)) == len(mod.TARGET_MANAGERS)


def _atom(*entries: tuple[int, str]) -> bytes:
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
    ]
    for cik, title in entries:
        parts.append(
            f"<entry><id>urn:tag:www.sec.gov:cik={cik:010d}</id><title>{title}</title></entry>"
        )
    parts.append("</feed>")
    return "".join(parts).encode()


def _submissions(*forms: str) -> bytes:
    return json.dumps({"filings": {"recent": {"form": list(forms)}}}).encode()


def test_cik_has_13f_separates_submissions_reachability_from_13f_count(monkeypatch):
    monkeypatch.setattr(mod, "_http_get", lambda url: _submissions("10-K", "10-Q"))
    assert mod.cik_has_13f(123) == (True, 0)


def test_cik_has_13f_counts_hr_and_amendments(monkeypatch):
    monkeypatch.setattr(mod, "_http_get", lambda url: _submissions("13F-HR", "13F-HR/A", "10-K"))
    assert mod.cik_has_13f(123) == (True, 2)


def test_cik_has_13f_false_when_submissions_unreachable(monkeypatch):
    def boom(url):
        raise OSError("HTTP 404 Not Found")

    monkeypatch.setattr(mod, "_http_get", boom)
    assert mod.cik_has_13f(123) == (False, 0)


def test_edgar_queries_include_suffix_stripped_and_punctuation_normalized_forms():
    queries = mod.edgar_queries("MetLife Inc")
    assert "MetLife Inc" in queries
    assert "metlife" in queries

    rowe = mod.edgar_queries("T. Rowe Price Associates")
    assert "T. Rowe Price Associates" in rowe
    assert "t rowe price associates" in rowe
    assert "rowe price associates" in rowe

    bank = mod.edgar_queries("Bank of New York Mellon")
    assert "Bank of New York Mellon" in bank
    assert "bank new york" in bank


def test_parse_edgar_feed_extracts_ciks_and_titles():
    raw = _atom((1, "Alpha Capital"), (2, "Alpha Capital Advisors"))
    assert mod.parse_edgar_feed(raw) == [
        (1, "Alpha Capital"),
        (2, "Alpha Capital Advisors"),
    ]


def test_resolve_cik_edgar_skips_exact_match_without_13f(monkeypatch):
    feed = _atom((1, "Alpha Capital"), (2, "Alpha Capital Advisors"))
    counts = {1: 0, 2: 7}

    def fake_fetch(url):
        return feed

    def fake_count(cik):
        return counts[cik]

    cik, how = mod.resolve_cik_edgar(
        "Alpha Capital", fetch=fake_fetch, submissions_count=fake_count
    )
    assert cik == 2
    assert "Alpha Capital Advisors" in how


def test_resolve_cik_edgar_returns_none_without_any_13f(monkeypatch):
    feed = _atom((1, "Alpha Capital"), (2, "Alpha Capital Advisors"))

    def fake_fetch(url):
        return feed

    def fake_count(cik):
        return 0

    cik, how = mod.resolve_cik_edgar(
        "Alpha Capital", fetch=fake_fetch, submissions_count=fake_count
    )
    assert cik is None
    assert how == "no_13f_filer_in_name_matches"


def test_edgar_match_rank_requires_distinguishing_tokens():
    assert (
        mod._edgar_match_rank(
            "State Farm Mutual Automobile Insurance",
            "STATE FARM INVESTMENT MANAGEMENT CORP",
        )
        is not None
    )
    assert mod._edgar_match_rank("State Farm Mutual Automobile Insurance", "Bell Bank") is None
    assert mod._edgar_match_rank("Credit Suisse Group", "Amundi") is None
    assert mod._edgar_match_rank("Credit Suisse Group", "CREDIT SUISSE") is not None
    assert mod._edgar_match_rank("BlackRock Inc", "BlackRock Group LTD") is not None
    assert mod._edgar_match_rank("T. Rowe Price Associates", "T. ROWE PRICE ASSOCIATES") == 0


def test_resolve_cik_edgar_rejects_unrelated_candidates():
    feed = _atom((1, "Bell Bank"))

    def fake_fetch(url):
        return feed

    def fake_count(cik):
        return 101

    cik, how = mod.resolve_cik_edgar(
        "State Farm Mutual Automobile Insurance",
        fetch=fake_fetch,
        submissions_count=fake_count,
    )
    assert cik is None
    assert how == "no_name_match"


def test_resolve_manager_cik_falls_back_to_edgar_when_ticker_has_no_13f():
    title_index = {"alpha capital": [{"cik_str": "1", "ticker": "ABC", "title": "Alpha Capital"}]}
    feed = _atom((2, "Alpha Capital Advisors"))

    def fake_fetch(url):
        return feed

    def fake_count(cik):
        return 0 if cik == 1 else 7

    cik, source = mod.resolve_manager_cik(
        "Alpha Capital",
        title_index,
        fetch=fake_fetch,
        submissions_count=fake_count,
    )
    assert cik == 2
    assert source.startswith("edgar:")


def test_resolve_manager_cik_uses_tickers_when_it_has_13f():
    title_index = {"alpha capital": [{"cik_str": "1", "ticker": "ABC", "title": "Alpha Capital"}]}

    def fake_fetch(url):
        raise AssertionError("EDGAR should not be consulted")

    def fake_count(cik):
        return 5

    cik, source = mod.resolve_manager_cik(
        "Alpha Capital",
        title_index,
        fetch=fake_fetch,
        submissions_count=fake_count,
    )
    assert cik == 1
    assert source == "company_tickers"


def test_resolve_manager_cik_uses_alias_when_direct_fails():
    direct = _atom((1, "EDMP, INC."))
    alias = _atom((2, "CANADA LIFE ASSURANCE CO"))

    def fake_fetch(url):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("company", [""])[0]
        return alias if "canada" in query.lower() else direct

    def fake_count(cik):
        return 0 if cik == 1 else 119

    cik, source = mod.resolve_manager_cik(
        "Great-West Lifeco",
        {},
        fetch=fake_fetch,
        submissions_count=fake_count,
    )
    assert cik == 2
    assert source.startswith("alias:Canada Life:")


def test_edgar_match_rank_rejects_same_first_token_unrelated_entity():
    assert mod._edgar_match_rank("Fidelity Management", "FIDELITY D & D BANCORP INC") is None
    assert (
        mod._edgar_match_rank("Fidelity Management", "FIDELITY MANAGEMENT & RESEARCH") is not None
    )
