#!/usr/bin/env python3
"""
Generate the experiment lineage report from ``.experiments/experiments.jsonl``.

Thin CLI wrapper around the canonical generator in
``scripts/generate_experiment_lineage_report.py`` so there is one source of
truth for the committed ``EXPERIMENT_LINEAGE_REPORT.md``. Running this script
can therefore never rewrite the committed report into a different (drifted)
format.

Usage:
    python generate_experiment_lineage.py            # regenerate the report
    python generate_experiment_lineage.py --check    # verify it, write nothing
"""

from __future__ import annotations

import argparse
import contextlib
import io
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import generate_experiment_lineage_report as canonical  # noqa: E402

TIMESTAMP_PREFIX = "**Generated:**"


def _strip_timestamp(text: str) -> str:
    """Drop the wall-clock generation stamp, the only non-deterministic line."""
    return "\n".join(line for line in text.splitlines() if not line.startswith(TIMESTAMP_PREFIX))


def _regenerate(report_path: Path) -> str:
    """Regenerate the report into ``report_path`` and return its contents."""
    jsonl_path = ROOT / ".experiments" / "experiments.jsonl"
    if not jsonl_path.exists():
        print(f"Error: {jsonl_path} not found", file=sys.stderr)
        raise SystemExit(1)

    experiments = canonical.load_experiments(jsonl_path)
    with contextlib.redirect_stdout(io.StringIO()):
        canonical.generate_report(experiments, report_path)
    return report_path.read_text()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Regenerate or verify EXPERIMENT_LINEAGE_REPORT.md.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the committed report matches the corpus without writing it",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "EXPERIMENT_LINEAGE_REPORT.md",
        help="report path to write (default: the committed report)",
    )
    args = parser.parse_args(argv)

    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            regenerated = _strip_timestamp(_regenerate(Path(tmp) / "EXPERIMENT_LINEAGE_REPORT.md"))
        committed = _strip_timestamp(args.output.read_text())
        if regenerated != committed:
            print(
                f"DRIFT: {args.output} does not match the regenerated report; "
                "run `python generate_experiment_lineage.py` to refresh it.",
                file=sys.stderr,
            )
            return 1
        print(f"OK: {args.output} matches the regenerated report.")
        return 0

    _regenerate(args.output)
    print(f"Report written to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
