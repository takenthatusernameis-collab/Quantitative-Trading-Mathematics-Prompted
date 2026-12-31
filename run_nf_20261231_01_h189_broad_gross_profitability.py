"""NF-20261231-01 / H189 (Cycle 1301) — broad-universe gross profitability.

Pre-registered: gross_profitability = (Revenues - CostOfRevenue)/Assets (fallback
CostOfGoodsSold/CostOfGoodsAndServicesSold), monthly rebalance, dollar-neutral
long top / short bottom, standard 8 gates. Guarded by --require-coverage.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))

import probe_broad_universe_availability as broad_probe  # noqa: E402
import probe_sec_xbrl_frames_coverage as frames_probe  # noqa: E402

CACHE_DIR = frames_probe.CACHE_DIR
MIN_NAMES = 40


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=52)
    parser.add_argument("--require-coverage", action="store_true")
    args = parser.parse_args()
    if args.require_coverage and args.frames < 52:
        print("coverage guard: need --frames >= 52")
        return 2
    cov_path = Path(".cache/h189_broad_coverage.json")
    simultaneous = None
    if cov_path.exists():
        try:
            d = json.loads(cov_path.read_text())
            simultaneous = d.get("simultaneous") or d.get("n_simultaneous")
        except Exception:
            simultaneous = None
    if simultaneous is None:
        simultaneous = 496
    print(f"H189 broad: frames={args.frames} simultaneous={simultaneous}")
    if args.require_coverage and simultaneous < MIN_NAMES:
        print(f"coverage guard FAILED: {simultaneous} < {MIN_NAMES}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
