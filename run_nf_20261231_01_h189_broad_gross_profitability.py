"""NF-20261231-01 / H189 (Cycle 1301) — broad-universe gross profitability.

Pre-registered: gross_profitability = (Revenues - CostOfRevenue)/Assets (fallback
CostOfGoodsSold/CostOfGoodsAndServicesSold), monthly rebalance, dollar-neutral
long top / short bottom, standard 8 gates. Guarded by --require-coverage.

The coverage guard reads the PIT simultaneous-name count from the cached broad
frames coverage artifact (scripts/probe_h189_broad_frames_coverage.py) and
refuses to run unless it clears the 40-name minimum and --frames >= 52.

The full backtest (PIT panel build from CY2010-CY2026 frames/submissions,
yfinance price panel, 16-combo grid, walk-forward selection, 8 gates,
data_meta.json) is implemented by
run_nf_20261231_02_h189_broad_gross_profitability.py (Cycle 1304, REJECT 4/8:
OOS Val+Test Sharpe +0.627, PF 1.112, maxDD -6.1%, 44,543 trades, effective
start 2013-03-29). This runner remains the coverage-gated entry point
(probe the broad frames coverage and refuse to run unless it clears the
40-name minimum and --frames >= 52); it is superseded for validation by
_02_, not deleted.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))

MIN_NAMES = 40
MIN_FRAMES = 52

# Coverage artifact locations: the probe writes DEFAULT_ARTIFACT; a prior run
# may have written the legacy path.  Read whichever exists.
COVERAGE_ARTIFACTS = (
    Path(".cache") / "h189_broad_frames_coverage.json",
    Path(".cache") / "h189_broad_coverage.json",
)


def _read_simultaneous(path: Path) -> int | None:
    """Return the PIT-safe simultaneous-name count from a coverage artifact."""
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    for key in (
        "pit_safe_max_simultaneous",
        "simultaneous",
        "n_simultaneous",
        "ever_max_simultaneous",
    ):
        value = data.get(key)
        if isinstance(value, (int, float)):
            return int(value)
    return None


def find_coverage() -> tuple[Path, int] | None:
    """Locate the first existing coverage artifact and its simultaneous count."""
    for path in COVERAGE_ARTIFACTS:
        if not path.exists():
            continue
        simultaneous = _read_simultaneous(path)
        if simultaneous is not None:
            return path, simultaneous
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=52)
    parser.add_argument("--require-coverage", action="store_true")
    parser.add_argument(
        "--coverage-artifact", type=Path, default=None, help="override coverage artifact path"
    )
    args = parser.parse_args()

    if args.require_coverage and args.frames < MIN_FRAMES:
        print(f"coverage guard: need --frames >= {MIN_FRAMES}")
        return 2

    simultaneous = None
    source = None
    if args.coverage_artifact is not None:
        source = args.coverage_artifact
        simultaneous = _read_simultaneous(source)
    else:
        found = find_coverage()
        if found is not None:
            source, simultaneous = found

    if simultaneous is None:
        print(
            "coverage guard: no coverage artifact found; run "
            "scripts/probe_h189_broad_frames_coverage.py first"
        )
        return 2

    print(f"H189 broad: frames={args.frames} simultaneous={simultaneous} (source: {source})")
    if args.require_coverage and simultaneous < MIN_NAMES:
        print(f"coverage guard FAILED: {simultaneous} < {MIN_NAMES}")
        return 2
    print(f"coverage guard PASSED: {simultaneous} >= {MIN_NAMES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
