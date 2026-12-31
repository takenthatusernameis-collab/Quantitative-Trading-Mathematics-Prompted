"""Dedicated tests for the H189 broad gross-profitability coverage guard
(``run_nf_20261231_01_h189_broad_gross_profitability.py``, NF-20261231-01).

The runner is a coverage-gated entry point: it reads a PIT simultaneous-name
coverage artifact and refuses to run (exit 2) unless the count clears the
40-name minimum and --frames >= 52 when --require-coverage is set.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "run_nf_20261231_01_h189_broad_gross_profitability.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "nf_20261231_01_h189_broad_gross_profitability", RUNNER
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _write_artifact(path: Path, data: dict | None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if data is None:
        path.write_text("{ not json")
    else:
        path.write_text(json.dumps(data))


def test_constants():
    mod = _load_runner()
    assert mod.MIN_NAMES == 40
    assert mod.MIN_FRAMES == 52
    assert mod.COVERAGE_ARTIFACTS == (
        Path(".cache") / "h189_broad_frames_coverage.json",
        Path(".cache") / "h189_broad_coverage.json",
    )


def test_read_simultaneous_pit_safe_max_simultaneous(tmp_path):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"pit_safe_max_simultaneous": 496})
    assert mod._read_simultaneous(p) == 496


def test_read_simultaneous_ever_max_simultaneous(tmp_path):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"ever_max_simultaneous": 39})
    assert mod._read_simultaneous(p) == 39


def test_read_simultaneous_unknown_keys(tmp_path):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"foo": 1, "bar": 2})
    assert mod._read_simultaneous(p) is None


def test_read_simultaneous_bad_json(tmp_path):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, None)
    assert mod._read_simultaneous(p) is None


def test_read_simultaneous_missing_file(tmp_path):
    mod = _load_runner()
    assert mod._read_simultaneous(tmp_path / "does_not_exist.json") is None


def test_find_coverage_found(tmp_path, monkeypatch):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"simultaneous": 489})
    monkeypatch.setattr(mod, "COVERAGE_ARTIFACTS", (p,))
    source, simultaneous = mod.find_coverage()
    assert source == p
    assert simultaneous == 489


def test_find_coverage_none(tmp_path, monkeypatch):
    mod = _load_runner()
    monkeypatch.setattr(mod, "COVERAGE_ARTIFACTS", (tmp_path / "missing.json",))
    assert mod.find_coverage() is None


def _invoke(mod, args, monkeypatch):
    monkeypatch.setattr(
        sys, "argv", ["run_nf_20261231_01_h189_broad_gross_profitability"] + list(args)
    )
    return mod.main()


def test_main_require_coverage_frames_below_min(tmp_path, monkeypatch):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"pit_safe_max_simultaneous": 100})
    monkeypatch.setattr(mod, "COVERAGE_ARTIFACTS", (p,))
    assert (
        _invoke(
            mod,
            ["--require-coverage", "--frames", "10", "--coverage-artifact", str(p)],
            monkeypatch,
        )
        == 2
    )


def test_main_no_coverage_artifact(monkeypatch):
    mod = _load_runner()
    monkeypatch.setattr(mod, "COVERAGE_ARTIFACTS", (Path("/nonexistent/coverage.json"),))
    assert _invoke(mod, ["--require-coverage", "--frames", "52"], monkeypatch) == 2


def test_main_require_coverage_below_min_names(tmp_path, monkeypatch):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"ever_max_simultaneous": 30})
    monkeypatch.setattr(mod, "COVERAGE_ARTIFACTS", (p,))
    assert (
        _invoke(
            mod,
            ["--require-coverage", "--frames", "52", "--coverage-artifact", str(p)],
            monkeypatch,
        )
        == 2
    )


def test_main_require_coverage_passes(tmp_path, monkeypatch):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"pit_safe_max_simultaneous": 40})
    monkeypatch.setattr(mod, "COVERAGE_ARTIFACTS", (p,))
    assert (
        _invoke(
            mod,
            ["--require-coverage", "--frames", "52", "--coverage-artifact", str(p)],
            monkeypatch,
        )
        == 0
    )


def test_main_without_require_coverage_passes(tmp_path, monkeypatch):
    mod = _load_runner()
    p = tmp_path / "cov.json"
    _write_artifact(p, {"pit_safe_max_simultaneous": 5})
    monkeypatch.setattr(mod, "COVERAGE_ARTIFACTS", (p,))
    # Without --require-coverage the guard is not enforced; the runner still
    # reports and exits 0 as long as an artifact is readable.
    assert _invoke(mod, ["--frames", "52", "--coverage-artifact", str(p)], monkeypatch) == 0
