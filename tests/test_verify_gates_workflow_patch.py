"""Tests for ``scripts/verify_gates_workflow_patch.py``.

The script is the executable ratchet for the maintainer-gated workflow fix: it
must (a) flag exactly the assertions ``tests/test_gates_workflow.py`` pins,
(b) apply the pending patch to a throwaway copy without touching the working
tree, (c) fail closed on a stale or incomplete patch, and (d) accept the
already-fixed state so it stays green after the maintainer lands the change.

The synthetic fixtures below exercise the state machine; the final test runs
the script against this repository so either "the live workflow is fixed" or
"the committed patch resolves it" is continuously proven. One further test
guards against mirror drift: the script re-implements the contract
assertions in ``contract_violations``, so if ``tests/test_gates_workflow.py``
ever gains an assertion the mirror does not know about, the script could
report PATCH VERIFIED for a workflow the real contract test still rejects.
That test materialises the patched (or already-fixed) workflow in a throwaway
tree together with a copy of the real contract test and runs it there, so
mirror and real assertions are continuously proven equivalent on this repo.
The scope tests guard the separate invariant that the pending patch may touch
only the workflow: a patch that also edits tests, packaging, or another
workflow must fail closed before it can be reported as safe.
"""

from __future__ import annotations

import difflib
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_gates_workflow_patch.py"
PATCH_RELPATH = Path("patches") / "0001-gates-workflow-contract-fix.patch"
WORKFLOW_RELPATH = Path(".github") / "workflows" / "gates.yml"

pytestmark = pytest.mark.skipif(
    shutil.which("git") is None, reason="git apply is required to verify the patch"
)

PRE_FIX_YAML = """\
on:
  push:
    branches: [main]
    paths:
      - 'src/**'
      - 'tests/**'
      - 'run_*.py'
  pull_request:
    branches: [main]
    paths:
      - 'src/**'
      - 'tests/**'
      - 'run_*.py'
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - name: Install deps
        run: pip install -r requirements.txt
      - name: Ruff check
        run: python -m ruff check src tests run_*.py
      - name: Ruff format check
        run: python -m ruff format --check src tests run_*.py
  research_gates:
    runs-on: ubuntu-latest
    steps:
      - name: Install deps
        run: pip install -r requirements.txt
      - name: Run gates
        run: python -m pytest -q -W error --cov=qtr
"""

FIXED_YAML = """\
on:
  push:
    branches: [main]
    paths:
      - 'src/**'
      - 'tests/**'
      - 'run_*.py'
      - 'scripts/**'
  pull_request:
    branches: [main]
    paths:
      - 'src/**'
      - 'tests/**'
      - 'run_*.py'
      - 'scripts/**'
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - name: Install deps
        run: pip install -r requirements.txt
      - name: Install package editably
        run: python -m pip install -e . --no-deps
      - name: Ruff check
        run: python -m ruff check src tests run_*.py scripts
      - name: Ruff format check
        run: python -m ruff format --check src tests run_*.py scripts
  research_gates:
    runs-on: ubuntu-latest
    steps:
      - name: Install deps
        run: pip install -r requirements.txt
      - name: Install package editably
        run: python -m pip install -e . --no-deps
      - name: Backtest performance regression gate
        run: python scripts/backtest_perf_regression_gate.py
      - name: Run gates
        run: python -m pytest -q -W error --cov=qtr
"""

UNRELATED_YAML = """\
name: other
on:
  workflow_dispatch:
jobs:
  only_job:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""


def _load_script():
    spec = importlib.util.spec_from_file_location("verify_gates_workflow_patch", SCRIPT)
    assert spec is not None and spec.loader is not None, f"cannot load {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _unified_patch(
    old: str,
    new: str,
    old_path: str = ".github/workflows/gates.yml",
    new_path: str = ".github/workflows/gates.yml",
) -> str:
    return "".join(
        difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=f"a/{old_path}",
            tofile=f"b/{new_path}",
        )
    )


def _write_repo(tmp_path: Path, workflow_text: str, patch_text: str) -> Path:
    workflow = tmp_path / WORKFLOW_RELPATH
    workflow.parent.mkdir(parents=True, exist_ok=True)
    workflow.write_text(workflow_text)
    patch = tmp_path / PATCH_RELPATH
    patch.parent.mkdir(parents=True)
    patch.write_text(patch_text)
    return tmp_path


def test_pre_fix_workflow_fails_all_seven_assertions():
    module = _load_script()
    violations = module.contract_violations(yaml.safe_load(PRE_FIX_YAML))

    assert len(violations) == 7
    assert any("ruff check" in violation for violation in violations)
    assert any("ruff format" in violation for violation in violations)
    assert any("pip install -e . --no-deps" in violation for violation in violations)
    assert any("backtest_perf_regression_gate.py" in violation for violation in violations)
    assert sum("scripts/**" in violation for violation in violations) == 2


def test_fixed_workflow_has_no_violations():
    module = _load_script()
    assert module.contract_violations(yaml.safe_load(FIXED_YAML)) == []


@pytest.mark.parametrize("document", [None, "gates", {}, {"jobs": []}, {"on": None, "jobs": {}}])
def test_malformed_documents_are_reported_not_raised(document):
    module = _load_script()
    violations = module.contract_violations(document)
    assert len(violations) == 7


def test_patched_workflow_text_applies_diff_to_throwaway_copy(tmp_path):
    module = _load_script()
    _write_repo(tmp_path, PRE_FIX_YAML, _unified_patch(PRE_FIX_YAML, FIXED_YAML))
    workflow = tmp_path / WORKFLOW_RELPATH

    patched = module.patched_workflow_text(workflow, tmp_path / PATCH_RELPATH)

    assert yaml.safe_load(patched) == yaml.safe_load(FIXED_YAML)
    assert workflow.read_text() == PRE_FIX_YAML


def test_patched_workflow_text_rejects_stale_patch(tmp_path):
    module = _load_script()
    _write_repo(tmp_path, PRE_FIX_YAML, _unified_patch(UNRELATED_YAML, FIXED_YAML))

    with pytest.raises(module.PatchApplicationError):
        module.patched_workflow_text(tmp_path / WORKFLOW_RELPATH, tmp_path / PATCH_RELPATH)


def test_main_reports_contract_satisfied_for_fixed_live_workflow(tmp_path, capsys):
    module = _load_script()
    _write_repo(tmp_path, FIXED_YAML, "placeholder\n")

    assert module.main(["--repo-root", str(tmp_path)]) == 0
    assert "CONTRACT SATISFIED" in capsys.readouterr().out


def test_main_verifies_pending_patch(tmp_path, capsys):
    module = _load_script()
    _write_repo(tmp_path, PRE_FIX_YAML, _unified_patch(PRE_FIX_YAML, FIXED_YAML))

    assert module.main(["--repo-root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "PATCH VERIFIED" in out
    assert "resolves all 7 violation(s)" in out


def test_main_fails_on_stale_patch(tmp_path, capsys):
    module = _load_script()
    _write_repo(tmp_path, PRE_FIX_YAML, _unified_patch(UNRELATED_YAML, FIXED_YAML))

    assert module.main(["--repo-root", str(tmp_path)]) == 1
    assert "PATCH VERIFICATION FAILED" in capsys.readouterr().out


def test_main_fails_on_incomplete_patch(tmp_path, capsys):
    module = _load_script()
    partial = PRE_FIX_YAML.replace(
        "      - 'run_*.py'\n", "      - 'run_*.py'\n      - 'scripts/**'\n"
    )
    _write_repo(tmp_path, PRE_FIX_YAML, _unified_patch(PRE_FIX_YAML, partial))

    assert module.main(["--repo-root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "still fails 5 contract assertion(s)" in out


def test_pending_patch_scope_is_workflow_only():
    module = _load_script()

    assert module.patch_touched_paths(ROOT / PATCH_RELPATH) == [WORKFLOW_RELPATH.as_posix()]
    assert module.patch_scope_violation(ROOT / PATCH_RELPATH) is None


def test_main_fails_on_patch_touching_out_of_scope_paths(tmp_path, capsys):
    module = _load_script()
    patch = _unified_patch(PRE_FIX_YAML, FIXED_YAML) + _unified_patch(
        "old\n",
        "new\n",
        old_path="tests/test_gates_workflow.py",
        new_path="tests/test_gates_workflow.py",
    )
    _write_repo(tmp_path, PRE_FIX_YAML, patch)

    assert module.main(["--repo-root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "scope violation" in out
    assert "tests/test_gates_workflow.py" in out


def test_main_fails_on_patch_not_touching_workflow(tmp_path, capsys):
    module = _load_script()
    patch = _unified_patch(
        "old\n",
        "new\n",
        old_path="tests/test_gates_workflow.py",
        new_path="tests/test_gates_workflow.py",
    )
    _write_repo(tmp_path, PRE_FIX_YAML, patch)

    assert module.main(["--repo-root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "scope violation" in out
    assert "touches non-workflow path(s)" in out
    assert "tests/test_gates_workflow.py" in out


def test_main_reports_missing_inputs(tmp_path, capsys):
    module = _load_script()
    assert module.main(["--repo-root", str(tmp_path)]) == 2
    assert "MISSING:" in capsys.readouterr().out


def test_live_repository_is_fixed_or_patch_resolves_it(capsys):
    module = _load_script()

    assert module.main(["--repo-root", str(ROOT)]) == 0
    out = capsys.readouterr().out
    assert "CONTRACT SATISFIED" in out or "PATCH VERIFIED" in out


def test_patched_live_workflow_passes_real_contract_test(tmp_path):
    """The patched workflow must pass the real contract test, not just the mirror.

    ``contract_violations`` in the verifier script duplicates the assertions
    of ``tests/test_gates_workflow.py``; this test runs that real test file
    against the patched (or already-fixed) workflow in a throwaway tree, so
    any drift between the mirror and the real assertions fails here instead
    of surfacing as a false PATCH VERIFIED. The contract test only reads
    YAML, so the throwaway tree needs no ``conftest.py``.
    """
    module = _load_script()
    live_workflow = ROOT / WORKFLOW_RELPATH
    live_text = live_workflow.read_text()
    if module.contract_violations(yaml.safe_load(live_text)):
        target_text = module.patched_workflow_text(live_workflow, ROOT / PATCH_RELPATH)
    else:
        target_text = live_text

    workflow = tmp_path / WORKFLOW_RELPATH
    workflow.parent.mkdir(parents=True)
    workflow.write_text(target_text)
    copied_tests = tmp_path / "tests"
    copied_tests.mkdir()
    shutil.copyfile(
        ROOT / "tests" / "test_gates_workflow.py", copied_tests / "test_gates_workflow.py"
    )
    shutil.copyfile(ROOT / "pyproject.toml", tmp_path / "pyproject.toml")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "tests/test_gates_workflow.py",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
