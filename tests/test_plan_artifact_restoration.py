"""Offline tests for scripts/plan_artifact_restoration.py (pure functions)."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.plan_artifact_restoration import (
    _hash_file,
    _recorded_hash,
    apply_plan,
    build_plan,
    is_h28_experiment,
)

ROOT = Path(__file__).resolve().parent.parent
PLANNER = ROOT / "scripts" / "plan_artifact_restoration.py"


def test_is_h28_experiment_true():
    assert is_h28_experiment({"metadata": {"name": "h28_causal_recert"}}) is True


def test_is_h28_experiment_false():
    assert is_h28_experiment({"metadata": {"name": "h197_foo"}}) is False
    assert is_h28_experiment({}) is False


def test_recorded_hash_valid():
    name = "artifact_" + "a" * 16
    assert _recorded_hash(name) == "a" * 16


def test_recorded_hash_none():
    assert _recorded_hash("nohash") is None
    assert _recorded_hash("short_abcd") is None


def test_hash_file(tmp_path: Path):
    p = tmp_path / "f.txt"
    p.write_text("hello", encoding="utf-8")
    expected = hashlib.sha256(b"hello").hexdigest()[:16]
    assert _hash_file(p) == expected


def test_build_plan_missing_and_matching(tmp_path: Path):
    # candidate with matching hash
    src = tmp_path / "src_artifact.json"
    content = b"payload"
    src.write_bytes(content)
    h = hashlib.sha256(content).hexdigest()[:16]
    artifact_name = f"artifact_{h}"
    missing = tmp_path / "missing" / "artifact.json"
    exp = {
        "metadata": {"experiment_id": "EXP1", "name": "foo"},
        "artifacts": {artifact_name: str(missing)},
    }
    idx = {missing.name: [src]}
    recoverable, unrecoverable, excluded = build_plan([exp], idx)
    assert len(recoverable) == 1
    assert recoverable[0]["exact_match"] is True
    assert len(unrecoverable) == 0
    assert len(excluded) == 0


def test_build_plan_unrecoverable():
    missing = Path("/tmp/does_not_exist_xyz/artifact.json")
    exp = {
        "metadata": {"experiment_id": "EXP2", "name": "bar"},
        "artifacts": {"nohash": str(missing)},
    }
    recoverable, unrecoverable, excluded = build_plan([exp], {})
    assert len(unrecoverable) == 1
    assert len(recoverable) == 0


def test_build_plan_h28_excluded(tmp_path: Path):
    src = tmp_path / "src_artifact.json"
    content = b"payload2"
    src.write_bytes(content)
    h = hashlib.sha256(content).hexdigest()[:16]
    artifact_name = f"artifact_{h}"
    missing = tmp_path / "missing2" / "artifact.json"
    exp = {
        "metadata": {"experiment_id": "EXP3", "name": "h28_causal_recertification"},
        "artifacts": {artifact_name: str(missing)},
    }
    idx = {missing.name: [src]}
    recoverable, unrecoverable, excluded = build_plan([exp], idx)
    assert len(excluded) == 1
    assert len(recoverable) == 0
    assert len(unrecoverable) == 0


def test_build_plan_h28_missing_without_source_is_unrecoverable():
    """An H28 row with no hash-exact source is unrecoverable, not excluded.

    Restoring is impossible when no source exists, so the H28 depth-one
    invariant is irrelevant; labelling it "contract-blocked" would misstate
    the remediation status.  See REPRODUCIBILITY_AUDIT_REPORT.md
    ("0 recoverable / 0 excluded / 25 unrecoverable").
    """
    missing = Path("/tmp/does_not_exist_xyz/artifact.json")
    exp = {
        "metadata": {"experiment_id": "EXP4", "name": "h28_causal_recertification"},
        "artifacts": {"artifact_" + "b" * 16: str(missing)},
    }
    recoverable, unrecoverable, excluded = build_plan([exp], {})
    assert len(unrecoverable) == 1
    assert len(recoverable) == 0
    assert len(excluded) == 0
    assert unrecoverable[0]["source_path"] == ""
    assert unrecoverable[0]["recorded_hash"] == "b" * 16


def _run_planner(cwd: Path, out_dir: Path) -> str:
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            sys.executable,
            str(PLANNER),
            "--report",
            str(out_dir / "plan.md"),
            "--csv",
            str(out_dir / "plan.csv"),
        ],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return (out_dir / "plan.csv").read_text(encoding="utf-8")


def test_cli_plan_is_cwd_independent(tmp_path: Path):
    """The plan must not depend on the caller's working directory."""
    root_csv = _run_planner(ROOT, tmp_path / "root")
    foreign_csv = _run_planner(tmp_path, tmp_path / "foreign")
    assert foreign_csv == root_csv


def _apply_row(root: Path, source_rel: str, target_rel: str, content: bytes) -> dict:
    source = root / source_rel
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()[:16]
    return {
        "artifact_name": source.name,
        "expected_path": target_rel,
        "recorded_hash": digest,
        "source_path": source_rel,
        "source_hash": digest,
        "exact_match": True,
    }


def test_apply_plan_copies_hash_exact_source(tmp_path: Path):
    row = _apply_row(tmp_path, "src/a.json", "missing/a.json", b"payload")
    applied = apply_plan([row], root=tmp_path)
    target = tmp_path / "missing" / "a.json"
    assert target.read_bytes() == b"payload"
    assert _hash_file(target) == row["recorded_hash"]
    assert len(applied) == 1
    assert applied[0]["target"] == str(target)


def test_apply_plan_dry_run_writes_nothing(tmp_path: Path):
    row = _apply_row(tmp_path, "src/a.json", "missing/a.json", b"payload")
    applied = apply_plan([row], root=tmp_path, dry_run=True)
    assert not (tmp_path / "missing" / "a.json").exists()
    assert len(applied) == 1


def test_apply_plan_refuses_existing_target(tmp_path: Path):
    row = _apply_row(tmp_path, "src/a.json", "missing/a.json", b"payload")
    target = tmp_path / "missing" / "a.json"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"different")
    with pytest.raises(AssertionError, match="refusing to overwrite"):
        apply_plan([row], root=tmp_path)


def test_apply_plan_refuses_drifted_source(tmp_path: Path):
    row = _apply_row(tmp_path, "src/a.json", "missing/a.json", b"payload")
    (tmp_path / "src" / "a.json").write_bytes(b"drifted")
    with pytest.raises(AssertionError, match="source hash changed"):
        apply_plan([row], root=tmp_path)


def test_apply_plan_refuses_missing_source(tmp_path: Path):
    row = _apply_row(tmp_path, "src/a.json", "missing/a.json", b"payload")
    (tmp_path / "src" / "a.json").unlink()
    with pytest.raises(AssertionError, match="planned source missing"):
        apply_plan([row], root=tmp_path)
