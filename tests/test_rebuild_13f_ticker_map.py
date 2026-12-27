from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "rebuild_13f_ticker_map",
    ROOT / "scripts" / "rebuild_13f_ticker_map.py",
)
assert spec and spec.loader
script = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = script
spec.loader.exec_module(script)


def _holdings(rows: list[tuple[str, str, float]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["cusip", "issuer", "value"])


def _titles(*names: str) -> dict[str, list[str]]:
    return {script.normalize_name(name): [ticker] for name, ticker in names}


def test_normalize_name_strips_corporate_suffixes():
    assert script.normalize_name("Apple Inc.") == "APPLE"
    assert script.normalize_name("Bank of America Corporation") == "BANK OF AMERICA"


def test_build_map_maps_large_caps_and_etfs():
    holdings = _holdings(
        [
            ("037833100", "APPLE INC", 1000.0),
            ("025816109", "AMERICAN EXPRESS CO", 900.0),
            ("191216100", "COCA COLA CO", 800.0),
            ("060505104", "BANK AMER CORP", 700.0),
            ("78462F103", "SPDR S&P 500 ETF TR", 600.0),
            ("46090E103", "INVESCO QQQ TR", 500.0),
            ("084670702", "BERKSHIRE HATHAWAY INC DEL", 400.0),
        ]
    )
    titles = _titles(
        ("Apple Inc.", "AAPL"),
        ("American Express Co", "AXP"),
        ("Coca-Cola Co", "KO"),
        ("Bank of America Corporation", "BAC"),
        ("SPDR S&P 500 ETF TRUST", "SPY"),
        ("Invesco Exchange Traded Fund Trust", "QQQ"),
        ("Berkshire Hathaway Inc. Class B", "BRK-B"),
    )
    mapping = script.build_cusip_ticker_map(holdings, titles)
    assert mapping["037833100"] == "AAPL"
    assert mapping["025816109"] == "AXP"
    assert mapping["191216100"] == "KO"
    assert mapping["060505104"] == "BAC"
    assert mapping["78462F103"] == "SPY"
    assert mapping["46090E103"] == "QQQ"
    assert mapping["084670702"] == "BRK-B"


def test_dominant_issuer_wins_for_multi_issuer_cusip():
    holdings = _holdings(
        [
            ("037833100", "APPLE INC", 1000.0),
            ("037833100", "BlackRock Inc", 1.0),
        ]
    )
    titles = _titles(("Apple Inc.", "AAPL"), ("BlackRock Inc", "BLK"))
    mapping = script.build_cusip_ticker_map(holdings, titles)
    assert mapping["037833100"] == "AAPL"


def test_top_cusips_bounds_the_map():
    holdings = _holdings([(f"00000000{i}", f"Company {i} Inc", float(1000 - i)) for i in range(5)])
    titles = _titles(*[(f"Company {i} Inc", f"T{i}") for i in range(5)])
    mapping = script.build_cusip_ticker_map(holdings, titles, top_cusips=2)
    assert len(mapping) == 2
    assert set(mapping) == {"000000000", "000000001"}


def test_unmatched_issuer_is_omitted():
    holdings = _holdings([("999999999", "A Wholly Foreign Entity With No Ticker", 1.0)])
    titles = _titles(("Apple Inc.", "AAPL"))
    mapping = script.build_cusip_ticker_map(holdings, titles)
    assert mapping == {}


def test_custom_cusip_override_wins():
    holdings = _holdings([("02079K305", "ALPHABET INC", 1000.0)])
    titles = _titles(("Alphabet Inc.", "GOOG"))
    mapping = script.build_cusip_ticker_map(
        holdings, titles, cusip_overrides={"02079K305": "GOOGL"}
    )
    assert mapping["02079K305"] == "GOOGL"


def test_main_missing_holdings_returns_two(tmp_path):
    missing = tmp_path / "absent.parquet"
    assert script.main(["--holdings", str(missing), "--map", str(tmp_path / "m.json")]) == 2
    assert not (tmp_path / "m.json").exists()


def test_main_writes_map_json(tmp_path):
    holdings = _holdings(
        [
            ("037833100", "APPLE INC", 1000.0),
            ("78462F103", "SPDR S&P 500 ETF TR", 900.0),
        ]
    )
    holdings_path = tmp_path / "holdings.parquet"
    holdings.to_parquet(holdings_path)
    map_path = tmp_path / "map.json"
    # Patch the SEC fetch so the test stays offline.
    script.load_sec_ticker_titles = lambda *a, **k: _titles(
        ("Apple Inc.", "AAPL"),
        ("SPDR S&P 500 ETF TRUST", "SPY"),
    )
    assert (
        script.main(
            ["--holdings", str(holdings_path), "--map", str(map_path), "--top-cusips", "10"]
        )
        == 0
    )
    loaded = json.loads(map_path.read_text())
    assert loaded["037833100"] == "AAPL"
    assert loaded["78462F103"] == "SPY"
