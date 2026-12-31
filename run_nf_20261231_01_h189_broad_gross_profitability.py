"""NF-20261231-01 / H189 (Cycle 1301) — broad-universe gross profitability.

Pre-registered: gross_profitability = (Revenues - CostOfRevenue)/Assets (fallback
CostOfGoodsSold/CostOfGoodsAndServicesSold), monthly rebalance, dollar-neutral
long top / short bottom, standard 8 gates. Guarded by --require-coverage.

This runner is a first-pass scaffold; full execution requires network/data.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))

import probe_broad_universe_availability as broad_probe  # noqa: E402
import probe_sec_xbrl_frames_coverage as frames_probe  # noqa: E402

CACHE_DIR = frames_probe.CACHE_DIR


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=52)
    parser.add_argument("--require-coverage", action="store_true")
    args = parser.parse_args()
    if args.require_coverage and args.frames < 52:
        print("coverage guard: need --frames >= 52")
        return 2
    print(f"H189 broad scaffold ready (frames={args.frames})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
