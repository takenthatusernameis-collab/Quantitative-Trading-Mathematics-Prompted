"""Regression guards for the H199 correction record.

The committed 12-frame H199 artifact is coverage-invalid: with the 90-day PIT lag the
first usable shares refresh is 2024-03-31, after train_end 2021-12-31 and val_end
2023-12-31, so train/val had zero market-cap observations. The corrected 52-frame
re-run is the current H199 verdict. These tests fail closed if the durable docs
regress to presenting the 12-frame artifact as current, or omit the correction.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
REGISTER = ROOT / "NEW_FAMILY_RESEARCH_REGISTER.md"
CORRECTION_ARTIFACT = "nf_20261122_04_size_premium_h199_correction_20261226"


def _h199_section() -> str:
    text = SPEC.read_text()
    start = text.index("## H199 (")
    end = text.index("\n## H200 (", start)
    return text[start:end]


def test_spec_h199_current_verdict_is_the_corrected_rerun():
    section = _h199_section()
    assert "Current execution verdict (Cycle 1127 correction" in section
    assert "REJECT 4/8" in section
    assert CORRECTION_ARTIFACT in section
    # The 12-frame result must be explicitly labelled superseded, not presented as current.
    assert "Superseded execution verdict" in section
    assert "coverage-invalid" in section


def test_register_records_cycle_1127_correction():
    register = REGISTER.read_text()
    assert "## Cycle 1127" in register
    assert CORRECTION_ARTIFACT in register
    assert "REJECT 4/8" in register
    assert "walk_forward_invalid: false" in register


def test_register_cycle_313_h199_line_marks_supersession():
    line = next(
        (
            candidate
            for candidate in REGISTER.read_text().splitlines()
            if "H199 (size premium on broad S&P 500/400/600" in candidate
        ),
        None,
    )
    assert line is not None, "Cycle 313 H199 summary line missing"
    assert "REJECT 3/8" in line
    assert "superseded by the Cycle 1127 correction" in line
    assert "REJECT 4/8" in line
