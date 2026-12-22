"""Tests for ``scripts/probe_sec_xbrl_frames_coverage.py`` (offline, no network).

The probe re-checks H189's "data-blocked" status on the SEC XBRL ``frames`` API,
which carries values + accession numbers but no filing date; the per-CIK
``submissions`` API supplies the accession->filingDate join needed for
point-in-time compliance.  Every network layer is stubbed: no HTTP request is
made.  The purpose of the probe is to *measure* whether the frames path can
field a >=40-name gross-profitability cross-section on H189's pre-registered
100-name universe; it finds 39 names ever / 32 simultaneous, below the minimum,
so H189 remains data-blocked even on this alternative source path.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "probe_sec_xbrl_frames_coverage.py"

spec = importlib.util.spec_from_file_location("probe_sec_xbrl_frames_coverage", SCRIPT)
assert spec is not None and spec.loader is not None, f"cannot load {SCRIPT}"
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def _fake_fetch(mapping: dict[str, str]):
    """Serve JSON strings keyed by first-substring URL match."""

    def _fetch(url: str, timeout: float = 30.0) -> bytes:
        for key, value in mapping.items():
            if key in url:
                return value.encode("utf-8")
        raise AssertionError(f"unexpected URL in test: {url}")

    return _fetch


def _ticker_map_json(pairs: dict[str, int]) -> bytes:
    raw = {str(i): {"ticker": t, "cik_str": c} for i, (t, c) in enumerate(pairs.items())}
    return json.dumps(raw).encode()


def _frame_rows(rows: list[dict]) -> bytes:
    return json.dumps(
        {"data": rows, "taxonomy": "us-gaap", "tag": "Revenues", "uom": "USD"}
    ).encode()


def _submissions_json(filings: list[dict]) -> bytes:
    return json.dumps(
        {
            "cik": 320193,
            "filings": {
                "recent": {
                    "accessionNumber": [f["accn"] for f in filings],
                    "form": [f["form"] for f in filings],
                    "filingDate": [f["date"] for f in filings],
                }
            },
        }
    ).encode()


def _setup(monkeypatch, tmp_path, fetch):
    """Isolate the probe from the real cache: point CACHE_DIR at tmp_path."""
    monkeypatch.setattr(mod, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(mod, "_http_get", fetch)


# --------------------------------------------------------------------------- #
# _ticker_map / company_tickers
# --------------------------------------------------------------------------- #


def test_ticker_map_resolves_tickers_to_ciks(monkeypatch, tmp_path):
    pairs = {"AAPL": 320193, "MSFT": 789019}
    fetch = _fake_fetch({"company_tickers.json": _ticker_map_json(pairs).decode()})
    _setup(monkeypatch, tmp_path, fetch)
    got = mod._ticker_map()
    assert got == pairs


# --------------------------------------------------------------------------- #
# _norm_accn
# --------------------------------------------------------------------------- #


def test_norm_accn_pads_accession_number():
    # "950170" is 6 digits -> zero-padded to width 10 is "0000950170".
    assert mod._norm_accn("0000950170-25-034843") == "0000950170-25-034843"
    assert mod._norm_accn("950170-25-34843") == "0000950170-25-34843"
    assert mod._norm_accn("0001140361-26-048649") == "0001140361-26-048649"


# --------------------------------------------------------------------------- #
# _annual_ends
# --------------------------------------------------------------------------- #


def test_annual_ends_keeps_plausible_annual_facts():
    points = [
        {"start": "2020-01-01", "end": "2020-12-31", "val": 100},  # 366 days
        {"start": "2019-01-01", "end": "2019-12-31", "val": 200},  # 365 days
        {"start": "2020-01-01", "end": "2020-03-31", "val": 300},  # quarterly -> drop
        {"start": None, "end": "2020-12-31", "val": 400},  # missing start -> drop
    ]
    got = mod._annual_ends(points)
    assert [p["val"] for p in got] == [100, 200]


# --------------------------------------------------------------------------- #
# _submissions
# --------------------------------------------------------------------------- #


def test_submissions_maps_accession_to_form_and_filing_date(monkeypatch, tmp_path):
    filings = [
        {"accn": "0000950170-25-034843", "form": "10-K", "date": "2026-02-15"},
        {"accn": "0001140361-26-048649", "form": "4", "date": "2026-12-17"},
    ]
    fetch = _fake_fetch({f"CIK{320193:010d}": _submissions_json(filings).decode()})
    _setup(monkeypatch, tmp_path, fetch)
    got = mod._submissions(320193, tmp_path)
    assert got["0000950170-25-034843"] == ("10-K", "2026-02-15")
    assert got["0001140361-26-048649"] == ("4", "2026-12-17")


# --------------------------------------------------------------------------- #
# _build_year
# --------------------------------------------------------------------------- #


def test_build_year_joins_frames_and_submissions_for_10k_only(monkeypatch, tmp_path):
    frames_rows = [
        {
            "cik": 320193,
            "start": "2020-01-01",
            "end": "2020-12-31",
            "val": 1000.0,
            "accn": "0000950170-25-034843",
        },
        {
            "cik": 320193,
            "start": "2020-01-01",
            "end": "2020-12-31",
            "val": 250.0,
            "accn": "0001140361-26-048649",
        },
    ]
    submissions_filings = [
        {"accn": "0000950170-25-034843", "form": "10-K", "date": "2026-02-15"},
        {"accn": "0001140361-26-048649", "form": "4", "date": "2026-12-17"},
    ]
    fetch = _fake_fetch(
        {
            "/frames/us-gaap/Revenues/USD/CY2020.json": _frame_rows(frames_rows).decode(),
            f"CIK{320193:010d}": _submissions_json(submissions_filings).decode(),
        }
    )
    _setup(monkeypatch, tmp_path, fetch)
    cik_map = {"AAPL": 320193}
    submissions = {320193: mod._submissions(320193, tmp_path)}
    frame = mod._build_year(2020, {"Revenues": "Revenues"}, cik_map, submissions)
    # Only the 10-K accession survives; the Form 4 accession is excluded.
    assert len(frame) == 1
    assert frame.iloc[0]["tag"] == "Revenues"
    assert frame.iloc[0]["filed"] == "2026-02-15"


def test_build_year_filters_unknown_cik(monkeypatch, tmp_path):
    frames_rows = [
        {
            "cik": 320193,
            "start": "2020-01-01",
            "end": "2020-12-31",
            "val": 1000.0,
            "accn": "0000950170-25-034843",
        },
    ]
    submissions_filings = [
        {"accn": "0000950170-25-034843", "form": "10-K", "date": "2026-02-15"},
    ]
    fetch = _fake_fetch(
        {
            "/frames/us-gaap/Revenues/USD/CY2020.json": _frame_rows(frames_rows).decode(),
            f"CIK{320193:010d}": _submissions_json(submissions_filings).decode(),
        }
    )
    _setup(monkeypatch, tmp_path, fetch)
    # cik_map resolves AAPL->320193; submissions only has 320193.
    cik_map = {"AAPL": 320193}
    submissions = {320193: mod._submissions(320193, tmp_path)}
    frame = mod._build_year(2020, {"Revenues": "Revenues"}, cik_map, submissions)
    assert len(frame) == 1


# --------------------------------------------------------------------------- #
# H189 conclusion gate: pairing must reach MIN_NAMES
# --------------------------------------------------------------------------- #


def test_pair_coverage_stays_below_minimum_on_stubbed_panels(monkeypatch, tmp_path):
    """Two issuers with revenue+cost for the same FY end -> below the 40-name minimum."""
    rev_rows = [
        {
            "cik": 111,
            "start": "2020-01-01",
            "end": "2020-12-31",
            "val": 1000.0,
            "accn": "0000000001-20-000001",
        },
        {
            "cik": 222,
            "start": "2020-01-01",
            "end": "2020-12-31",
            "val": 2000.0,
            "accn": "0000000002-20-000001",
        },
    ]
    cost_rows = [
        {
            "cik": 111,
            "start": "2020-01-01",
            "end": "2020-12-31",
            "val": 400.0,
            "accn": "0000000001-20-000002",
        },
        {
            "cik": 222,
            "start": "2020-01-01",
            "end": "2020-12-31",
            "val": 900.0,
            "accn": "0000000002-20-000002",
        },
    ]
    rev_subs = [
        {"accn": "0000000001-20-000001", "form": "10-K", "date": "2021-02-15"},
        {"accn": "0000000001-20-000002", "form": "10-K", "date": "2021-02-15"},
    ]
    cost_subs = [
        {"accn": "0000000002-20-000001", "form": "10-K", "date": "2021-02-15"},
        {"accn": "0000000002-20-000002", "form": "10-K", "date": "2021-02-15"},
    ]
    fetch = _fake_fetch(
        {
            "/frames/us-gaap/Revenues/USD/CY2020.json": _frame_rows(rev_rows).decode(),
            "/frames/us-gaap/CostOfGoodsAndServicesSold/USD/CY2020.json": _frame_rows(
                cost_rows
            ).decode(),
            f"CIK{111:010d}": _submissions_json(rev_subs).decode(),
            f"CIK{222:010d}": _submissions_json(cost_subs).decode(),
        }
    )
    _setup(monkeypatch, tmp_path, fetch)
    cik_map = {"AAA": 111, "BBB": 222}
    submissions = {c: mod._submissions(c, tmp_path) for c in cik_map.values()}
    frame = mod._build_year(
        2020,
        {"Revenues": "Revenues", "CostOfGoodsAndServicesSold": "CostOfGoodsAndServicesSold"},
        cik_map,
        submissions,
    )
    rev = frame[frame["tag"] == "Revenues"][["cik", "end"]].drop_duplicates()
    cost = frame[frame["tag"] == "CostOfGoodsAndServicesSold"][["cik", "end"]].drop_duplicates()
    n = len(rev.merge(cost, on=["cik", "end"], how="inner"))
    assert n == 2 < mod.MIN_NAMES
