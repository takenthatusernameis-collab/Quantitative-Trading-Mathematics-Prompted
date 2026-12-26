"""Tests for ``scripts/diagnose_h199_feature_coverage.py`` (offline, read-only)."""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "diagnose_h199_feature_coverage.py"
PROBE = ROOT / "scripts" / "probe_broad_universe_shares_availability.py"
COMMITTED_ARTIFACT = ROOT / ".experiments/nf_runs/nf_20261122_04_size_premium_20261123_004459"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


diag = _load(SCRIPT, "diagnose_h199_feature_coverage")
probe = _load(PROBE, "probe_broad_universe_shares_availability")


def _summary(artifact_dir: Path) -> dict:
    path = artifact_dir / "summary.json"
    if not path.exists():
        pytest.skip(f"H199 artifact not present: {artifact_dir}")
    return json.loads(path.read_text())


def _coverage_for(summary: dict) -> dict:
    data = summary["data"]
    periods = diag.frame_periods(int(data["frames_periods"]), dt.date.fromisoformat(data["end"]))
    return diag.assess_coverage(
        periods,
        data_start=pd.Timestamp(data["start"]),
        data_end=pd.Timestamp(data["end"]),
        train_end=pd.Timestamp(data["train_end"]),
        val_end=pd.Timestamp(data["val_end"]),
    )


def test_frame_periods_matches_probe():
    end = dt.date(2026, 11, 21)
    for n_quarters in (12, 48, 52):
        assert diag.frame_periods(n_quarters, end) == probe.frame_periods(n_quarters, end)


def test_h199_committed_artifact_leaves_train_and_val_empty():
    summary = _summary(COMMITTED_ARTIFACT)
    coverage = _coverage_for(summary)

    assert coverage["n_quarters"] == 12
    assert coverage["first_period"] == "CY2023Q4I"
    assert coverage["first_usable_refresh_date"] == "2024-03-31"
    assert coverage["train_covered"] is False
    assert coverage["val_covered"] is False
    assert coverage["coverage_insufficient"] is True

    report = diag.diagnose(COMMITTED_ARTIFACT)
    assert report["artifact"] == str(COMMITTED_ARTIFACT.relative_to(ROOT))
    assert report["coverage_insufficient"] is True
    assert report["selection_degenerate"] is True
    assert report["val_flat"] is True
    assert report["walk_forward_invalid"] is True


def test_full_history_window_covers_train_and_validation():
    periods = diag.frame_periods(52, dt.date(2026, 11, 21))
    coverage = diag.assess_coverage(
        periods,
        data_start=pd.Timestamp("2015-01-01"),
        data_end=pd.Timestamp("2026-11-21"),
        train_end=pd.Timestamp("2021-12-31"),
        val_end=pd.Timestamp("2023-12-31"),
    )
    assert coverage["first_usable_refresh_date"] == "2014-03-31"
    assert coverage["train_covered"] is True
    assert coverage["val_covered"] is True
    assert coverage["coverage_insufficient"] is False


def test_diagnostic_is_read_only():
    summary = _summary(COMMITTED_ARTIFACT)
    grid = COMMITTED_ARTIFACT / "grid.csv"

    def fingerprint() -> dict[str, str]:
        return {
            "summary": hashlib.sha256(
                (COMMITTED_ARTIFACT / "summary.json").read_bytes()
            ).hexdigest(),
            "grid": hashlib.sha256(grid.read_bytes()).hexdigest(),
        }

    before = fingerprint()
    diag.diagnose(COMMITTED_ARTIFACT)
    after = fingerprint()
    assert before == after
    assert summary["hypothesis"] == "H199"
