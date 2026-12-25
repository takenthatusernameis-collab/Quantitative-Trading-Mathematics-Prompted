"""Guard the ruff reproducibility invariant.

The published record quotes ``ruff check src tests run_*.py`` and
``ruff format --check src tests run_*.py`` as passing. Those commands are only
meaningful if ruff is declared in ``pyproject.toml``'s
``[project.optional-dependencies] lint`` and its configuration is committed
under ``[tool.ruff]*``. This test pins both so the reproducibility gap recorded
in HANDOFF.md cannot silently return.
"""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"


def _section(text: str, header: str) -> str:
    """Return the body of a TOML section (everything up to the next header)."""
    start = text.index(f"[{header}]") + len(f"[{header}]")
    rest = text[start:]
    end = len(rest)
    for index, line in enumerate(rest.splitlines()):
        if line.startswith("["):
            end = index
            break
    return "\n".join(rest.splitlines()[:end])


def test_ruff_is_declared_as_a_lint_dependency():
    """ruff must be an optional ``lint`` dependency so it is installable."""
    pyproject = PYPROJECT.read_text()
    deps = _section(pyproject, "project.optional-dependencies")
    assert 'lint = ["ruff>=0.6.0"]' in deps, (
        "ruff must be declared under [project.optional-dependencies] lint"
    )


def test_ruff_configuration_is_committed():
    """The [tool.ruff]* configuration must be committed so the quoted
    ruff commands are reproducible from the repository."""
    pyproject = PYPROJECT.read_text()
    for header in ("tool.ruff", "tool.ruff.lint", "tool.ruff.format"):
        assert f"[{header}]" in pyproject, f"missing committed [{header}] section"


def test_documented_lint_commands_include_scripts_and_match_patch():
    """The documented lint command must match the workflow patch's added command.

    The workflow fix adds ``scripts`` to both ruff invocations. If the quick
    start (``requirements.txt``), ``AGENTS.md``, or ``README.md`` keeps the
    pre-patch command, the documented gate and the CI gate disagree. The live
    workflow itself is pinned separately by ``tests/test_gates_workflow.py``.
    """
    patch = (ROOT / "patches" / "0001-gates-workflow-contract-fix.patch").read_text()
    patched_commands = set()
    for line in patch.splitlines():
        if line.startswith("+") and "run: python -m ruff " in line:
            patched_commands.add(line.split("run: ", 1)[1].strip())

    expected = {
        "python -m ruff check src tests run_*.py scripts",
        "python -m ruff format --check src tests run_*.py scripts",
    }
    assert expected <= patched_commands, (
        "the workflow patch must add the scripts-lint ruff commands; "
        f"found {sorted(patched_commands)}"
    )

    for doc in (ROOT / "AGENTS.md", ROOT / "README.md", ROOT / "requirements.txt"):
        text = doc.read_text()
        for command in expected:
            assert command in text, f"{doc.name} does not document {command!r}"
