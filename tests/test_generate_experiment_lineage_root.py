"""Pin the root-level lineage generator wrapper.

``generate_experiment_lineage.py`` must stay a thin, verifiable CLI around the
canonical ``scripts/generate_experiment_lineage_report.py``: it must never
rewrite the committed report as a side effect of a help/unknown invocation,
and it must surface drift instead of silently replacing the committed file.

This closes the drift footgun where running the root generator rewrote
``EXPERIMENT_LINEAGE_REPORT.md`` into a stale, differently formatted document
(and made `--help` a write).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "generate_experiment_lineage.py"
COMMITTED = ROOT / "EXPERIMENT_LINEAGE_REPORT.md"
TIMESTAMP_PREFIX = "**Generated:**"


def _strip_timestamp(text: str) -> str:
    """Drop the wall-clock generation stamp, the only non-deterministic line."""
    return "\n".join(line for line in text.splitlines() if not line.startswith(TIMESTAMP_PREFIX))


def _run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        cwd=cwd or ROOT,
    )


def test_help_exits_zero_and_writes_nothing(tmp_path: Path) -> None:
    before = COMMITTED.read_text()
    result = _run("--help", cwd=tmp_path)
    assert result.returncode == 0
    assert "--check" in result.stdout
    assert COMMITTED.read_text() == before
    assert list(tmp_path.iterdir()) == []


def test_check_accepts_the_committed_report() -> None:
    result = _run("--check")
    assert result.returncode == 0, result.stderr
    assert "OK:" in result.stdout


def test_check_detects_drift(tmp_path: Path) -> None:
    drifted = tmp_path / "EXPERIMENT_LINEAGE_REPORT.md"
    drifted.write_text(
        COMMITTED.read_text().replace("**Total Experiments:** 174", "**Total Experiments:** 173", 1)
    )
    result = _run("--check", "--output", str(drifted))
    assert result.returncode == 1
    assert "DRIFT" in result.stderr


def test_default_run_reproduces_the_committed_report(tmp_path: Path) -> None:
    out = tmp_path / "EXPERIMENT_LINEAGE_REPORT.md"
    result = _run("--output", str(out))
    assert result.returncode == 0, result.stderr
    assert out.is_file()
    assert _strip_timestamp(out.read_text()) == _strip_timestamp(COMMITTED.read_text())
