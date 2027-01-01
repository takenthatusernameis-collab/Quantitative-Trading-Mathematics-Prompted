"""Regression guard for the H202 pre-registration boundary.

H202 (analyst estimate-revision momentum) is an *unassigned draft*: it requires a
maintainer-authorized paid/consensus data source. Free sources are exhausted
(Cycle 313/319; N-CEN is a false premise), so the repository must not contain an
H202 runner, artifact, verdict, or high-water bump. This file fails closed if any
of those appear, or if the spec/AGENTS records stop marking the draft as not
executed at high-water H201.

If a maintainer authorizes H202, this guard and the H201->H202 bump must be
updated in the same change; until then the negative assertions are the contract.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "HYPOTHESIS_SPEC.md"
AGENTS = ROOT / "AGENTS.md"

GUARD = "tests/test_h202_not_fabricated.py"

DRAFT_HEADING = r"(?m)^## Draft: H202 pre-registration"
DRAFT_PHRASE = "PRE-REGISTRATION DRAFT ONLY"
NOT_EXECUTED_PHRASE = "NOT executed"
NO_ARTIFACT_PHRASE = "No runner exists, no artifact exists, no verdict exists"
HIGH_WATER_PHRASE = "high-water mark remains H201"
AGENTS_MARKER = "inventory-high-water-mark: H201"


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def _tracked_paths() -> list[str]:
    out = _git("ls-files", "-z")
    return [path for path in out.split("\0") if path]


def _h202_section() -> str:
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(DRAFT_HEADING, text)
    assert match is not None, "H202 draft heading not found in HYPOTHESIS_SPEC.md"
    nxt = re.search(r"(?m)^##(?!#) ", text[match.end() :])
    end = match.end() + nxt.start() if nxt else len(text)
    return text[match.start() : end]


@pytest.mark.parametrize(
    "phrase",
    [DRAFT_PHRASE, NOT_EXECUTED_PHRASE, NO_ARTIFACT_PHRASE, HIGH_WATER_PHRASE],
)
def test_h202_spec_section_is_marked_unexecuted_draft(phrase: str):
    assert phrase in _h202_section()


def test_agrees_high_water_is_h201():
    assert AGENTS_MARKER in AGENTS.read_text(encoding="utf-8")


def test_no_h202_runner_or_artifact_is_tracked():
    hits: list[str] = []
    for path in _tracked_paths():
        if path == GUARD:
            continue
        lower = path.lower()
        if "h202" in lower:
            hits.append(path)
            continue
        if path.endswith(".py") and path.startswith("run_"):
            if "h202" in (ROOT / path).read_text(encoding="utf-8", errors="ignore").lower():
                hits.append(path)
        elif path.endswith(".json") and path.startswith(".experiments/"):
            if "h202" in (ROOT / path).read_text(encoding="utf-8", errors="ignore").lower():
                hits.append(path)
    assert hits == [], f"H202 runner/artifact references in tracked files: {hits}"
