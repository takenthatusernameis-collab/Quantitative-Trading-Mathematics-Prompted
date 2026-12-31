import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "run_nf_20261231_01_h189_broad_gross_profitability.py"


def test_runner_importable():
    assert RUNNER.exists()


def test_runner_help():
    r = subprocess.run([sys.executable, str(RUNNER), "--help"], capture_output=True, text=True)
    assert r.returncode == 0
