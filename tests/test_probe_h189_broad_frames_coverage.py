"""Tests for ``scripts/probe_h189_broad_frames_coverage.py`` (offline, no network).

The probe extends the H189 frames coverage measurement from the 100-name S&P 100
snapshot to the broad S&P 500/400/600 universe. Every network layer is stubbed:
no HTTP request is made, and the probe's per-CIK submissions join, frames fetch,
universe resolution, PIT reference filtering, and exit code are all exercised
deterministically.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "probe_h189_broad_frames_coverage.py"

sys.path.insert(0, str(ROOT / "scripts"))

spec = importlib.util.spec_from_file_location("probe_h189_broad_frames_coverage", SCRIPT)
assert spec is not None and spec.loader is not None, f"cannot load {SCRIPT}"
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)

import probe_broad_universe_availability as broad_probe  # noqa: E402
import probe_sec_xbrl_frames_coverage as frames_probe  # noqa: E402


def _point(cik: int, end: str, accn: str, val: float) -> dict:
    return {"cik": cik, "end": end, "accn": accn, "val": val, "start": "2020-01-01"}


def _install_fixture(
    monkeypatch,
    *,
    broad_ciks: list[int],
    late_ciks: set[int] | None = None,
    extra_ciks: list[int] | None = None,
) -> None:
    late_ciks = late_ciks or set()
    extra_ciks = extra_ciks or []
    constituents = {
        "sp500": [f"T{i}" for i in range(len(broad_ciks))],
        "sp400": [],
        "sp600": [],
    }
    monkeypatch.setattr(broad_probe, "fetch_constituents", lambda fetch_fn=None: constituents)
    ticker_map = {f"T{i}": cik for i, cik in enumerate(broad_ciks)}
    monkeypatch.setattr(frames_probe, "_ticker_map", lambda: ticker_map)

    all_ciks = list(broad_ciks) + list(extra_ciks)

    def fake_frame(period, tag, taxonomy="us-gaap"):
        assert period.startswith("CY")
        year = int(period[2:])
        points = []
        for cik in all_ciks:
            if tag == "Revenues":
                points.append(_point(cik, f"{year}-12-31", f"rev-{cik}", 1000))
            elif tag == "CostOfRevenue":
                points.append(_point(cik, f"{year}-12-31", f"cost-{cik}", 400))
        return points

    monkeypatch.setattr(frames_probe, "_frame", fake_frame)

    def fake_submissions(cik, cache):
        out = {}
        for prefix in ("rev", "cost"):
            accn = f"{prefix}-{cik}"
            filed = "2027-01-01" if cik in late_ciks else "2021-02-15"
            out[frames_probe._norm_accn(accn)] = ("10-K", filed)
        return out

    monkeypatch.setattr(frames_probe, "_submissions", fake_submissions)


def _run(
    monkeypatch,
    tmp_path: Path,
    *,
    broad_ciks: list[int],
    late_ciks: set[int] | None = None,
    extra_ciks: list[int] | None = None,
    min_names: int = 40,
    artifact: Path | None = None,
) -> int:
    _install_fixture(
        monkeypatch,
        broad_ciks=broad_ciks,
        late_ciks=late_ciks,
        extra_ciks=extra_ciks,
    )
    return mod.run(
        years=(2020, 2020),
        universes="sp500",
        reference="2026-12-22",
        min_names=min_names,
        artifact=artifact,
        fetch_fn=lambda *a, **k: b"",
    )


def test_executable_on_enough_broad_names(tmp_path, monkeypatch):
    code = _run(
        monkeypatch,
        tmp_path,
        broad_ciks=list(range(1, 51)),
        artifact=tmp_path / "out.json",
    )
    assert code == 0
    summary = json.loads((tmp_path / "out.json").read_text())
    assert summary["executable"] is True
    assert summary["pit_safe_max_simultaneous"] == 50
    assert summary["pit_safe_paired_names"] == 50
    assert summary["ever_paired_names"] == 50
    assert summary["resolved_broad_ciks"] == 50
    assert summary["universe_tickers"] == 50


def test_data_blocked_below_minimum(tmp_path, monkeypatch):
    code = _run(
        monkeypatch,
        tmp_path,
        broad_ciks=list(range(1, 21)),
        artifact=tmp_path / "out.json",
    )
    assert code == 1
    summary = json.loads((tmp_path / "out.json").read_text())
    assert summary["executable"] is False
    assert summary["pit_safe_max_simultaneous"] == 20
    assert summary["pit_safe_paired_names"] == 20


def test_pit_reference_excludes_late_filings(tmp_path, monkeypatch):
    # 45 broad names, but 30 were filed after the PIT reference: only 15 are
    # point-in-time safe, so the cross-section is not executable despite 45
    # names having any filing.
    code = _run(
        monkeypatch,
        tmp_path,
        broad_ciks=list(range(1, 46)),
        late_ciks=set(range(1, 31)),
        artifact=tmp_path / "out.json",
    )
    assert code == 1
    summary = json.loads((tmp_path / "out.json").read_text())
    assert summary["ever_paired_names"] == 45
    assert summary["pit_safe_paired_names"] == 15
    assert summary["pit_safe_max_simultaneous"] == 15
    assert summary["executable"] is False


def test_non_broad_ciks_are_excluded(tmp_path, monkeypatch):
    # cik 999 has facts but is not in the broad ticker map, so it must not count.
    code = _run(
        monkeypatch,
        tmp_path,
        broad_ciks=list(range(1, 41)),
        extra_ciks=[999],
        artifact=tmp_path / "out.json",
    )
    assert code == 0
    summary = json.loads((tmp_path / "out.json").read_text())
    assert summary["resolved_broad_ciks"] == 40
    assert summary["pit_safe_max_simultaneous"] == 40
    assert summary["ever_paired_names"] == 40


def test_no_tickers_is_not_executable(tmp_path, monkeypatch):
    _install_fixture(monkeypatch, broad_ciks=[])
    code = mod.run(
        years=(2020, 2020),
        universes="sp500",
        reference="2026-12-22",
        min_names=40,
        artifact=None,
        fetch_fn=lambda *a, **k: b"",
    )
    assert code == 1


def test_best_pairing_is_global_max_across_years():
    # A later year with a lower max must not overwrite the global best pairing.
    rows = []
    for year, count, rev, other in (
        (2020, 30, "Revenues", "CostOfRevenue"),
        (2021, 10, "Revenues", "GrossProfit"),
    ):
        for i in range(count):
            cik = 1000 * year + i
            end = f"{year}-12-31"
            filed = f"{year + 1}-02-15"
            rows.append({"cik": cik, "end": end, "filed": filed, "tag": rev, "val": 1000})
            rows.append({"cik": cik, "end": end, "filed": filed, "tag": other, "val": 400})
    frame = pd.DataFrame(rows, columns=["cik", "end", "filed", "tag", "val"])
    names, per_year, best = mod._paired_counts(frame, None)
    assert per_year == {2020: 30, 2021: 10}
    assert best == {"pairing": "Revenues x CostOfRevenue", "simultaneous": 30}
    assert len(names) == 40


def test_universe_selection(monkeypatch):
    constituents = {
        "sp500": ["AAA", "BBB"],
        "sp400": ["CCC"],
        "sp600": ["DDD", "EEE"],
    }
    monkeypatch.setattr(broad_probe, "fetch_constituents", lambda fetch_fn=None: constituents)
    assert mod._broad_tickers("sp500") == {"AAA", "BBB"}
    assert mod._broad_tickers("sp400,sp600") == {"CCC", "DDD", "EEE"}
    assert mod._broad_tickers("all") == {"AAA", "BBB", "CCC", "DDD", "EEE"}
