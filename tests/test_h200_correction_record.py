"""Regression guards for the H200 correction record.

The committed 2026-11-25 H200 artifact is coverage-invalid: all eight
``wf_train_sharpe`` grid values were exactly ``0.0``, so the selected row was an
arbitrary tie-break and the OOS number was not selection-validated. The
coverage-enforced full re-run is the current H200 verdict. These tests fail
closed if the durable docs regress to presenting the 2026-11-25 artifact as
current, or omit the correction.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
REGISTER = ROOT / "NEW_FAMILY_RESEARCH_REGISTER.md"
CORRECTION_ARTIFACT = "nf_20261125_01_institutional_flow_h200_correction_20261227"


def _h200_section() -> str:
    text = SPEC.read_text()
    start = text.index("## H200 (")
    end = text.index("\n## H201 (", start)
    return text[start:end]


def test_spec_h200_current_verdict_is_the_corrected_rerun():
    section = _h200_section()
    assert "Current execution verdict (2026-12-27 correction)" in section
    assert "REJECT 3/8" in section
    assert CORRECTION_ARTIFACT in section
    # The 2026-11-25 result must be explicitly labelled superseded, not current.
    assert "Superseded execution verdict" in section
    assert "coverage-invalid" in section
    assert "REJECT 2/8" in section


def test_register_records_h200_correction_block():
    register = REGISTER.read_text()
    assert "## H200 correction (2026-12-27" in register
    assert CORRECTION_ARTIFACT in register
    assert "REJECT 3/8" in register
    assert "coverage-valid" in register


def test_register_cycle_313_h200_line_marks_supersession():
    line = next(
        (
            candidate
            for candidate in REGISTER.read_text().splitlines()
            if candidate.startswith("- H200 (institutional 13F flow):")
        ),
        None,
    )
    assert line is not None, "Cycle 313 H200 summary line missing"
    assert "REJECT 2/8" in line
    assert "superseded by the 2026-12-27 coverage-valid re-run" in line
    assert "REJECT 3/8" in line
    assert "224 names" in line
