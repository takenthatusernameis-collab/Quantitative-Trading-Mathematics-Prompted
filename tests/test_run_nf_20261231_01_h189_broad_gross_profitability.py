import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "run_nf_20261231_01_h189_broad_gross_profitability.py"


def test_runner_importable():
    assert RUNNER.exists()


def test_runner_help():
    r = subprocess.run([sys.executable, str(RUNNER), "--help"], capture_output=True, text=True)
    assert r.returncode == 0


def test_coverage_guard_passes_with_cached_artifact(tmp_path):
    """With a qualifying cached artifact (the real one records 496 simultaneous)."""
    cache = tmp_path / ".cache"
    cache.mkdir()
    (cache / "h189_broad_frames_coverage.json").write_text(
        json.dumps({"pit_safe_max_simultaneous": 496})
    )
    r = subprocess.run(
        [sys.executable, str(RUNNER), "--require-coverage", "--frames", "52"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert "coverage guard PASSED" in r.stdout
    assert "496" in r.stdout


def test_coverage_guard_fails_with_insufficient_frames():
    r = subprocess.run(
        [sys.executable, str(RUNNER), "--require-coverage", "--frames", "12"],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 2, r.stderr
    assert "need --frames >= 52" in r.stdout


def test_coverage_guard_fails_without_artifact(tmp_path):
    """With no coverage artifact present, the guard fails."""
    empty = tmp_path / "no_cache"
    empty.mkdir()
    artifact = empty / "h189_broad_frames_coverage.json"
    r = subprocess.run(
        [
            sys.executable,
            str(RUNNER),
            "--require-coverage",
            "--frames",
            "52",
            "--coverage-artifact",
            str(artifact),
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 2, r.stderr
    assert "no coverage artifact found" in r.stdout


def test_coverage_guard_fails_below_minimum_names(tmp_path):
    """A coverage artifact below 40 names fails the guard."""
    artifact = tmp_path / "h189_broad_frames_coverage.json"
    artifact.write_text(json.dumps({"pit_safe_max_simultaneous": 20}))
    r = subprocess.run(
        [
            sys.executable,
            str(RUNNER),
            "--require-coverage",
            "--frames",
            "52",
            "--coverage-artifact",
            str(artifact),
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 2, r.stderr
    assert "coverage guard FAILED: 20 < 40" in r.stdout


def test_coverage_guard_reads_pit_safe_max_simultaneous(tmp_path):
    """The runner reads pit_safe_max_simultaneous (not simultaneous/n_simultaneous)."""
    artifact = tmp_path / "h189_broad_frames_coverage.json"
    artifact.write_text(json.dumps({"pit_safe_max_simultaneous": 496}))
    r = subprocess.run(
        [
            sys.executable,
            str(RUNNER),
            "--require-coverage",
            "--frames",
            "52",
            "--coverage-artifact",
            str(artifact),
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert "simultaneous=496" in r.stdout


def test_coverage_guard_falls_back_to_simultaneous_key(tmp_path):
    artifact = tmp_path / "h189_broad_frames_coverage.json"
    artifact.write_text(json.dumps({"simultaneous": 42}))
    r = subprocess.run(
        [
            sys.executable,
            str(RUNNER),
            "--require-coverage",
            "--frames",
            "52",
            "--coverage-artifact",
            str(artifact),
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert "simultaneous=42" in r.stdout
