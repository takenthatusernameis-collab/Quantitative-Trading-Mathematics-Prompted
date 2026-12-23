# Quantitative Trading Mathematics (Prompted)

This repository contains a quantitative trading research codebase with experiment runners, backtesting infrastructure, and a large set of audited hypothesis tests (H1–H201).

## Quickstart

- Install dependencies and the editable package: `pip install -r requirements.txt && pip install -e . --no-deps`
- Run tests: `python -m pytest -q`
- Coverage-gated suite: `python -m pytest -q -W error --cov=qtr --cov-branch --cov-report=term-missing`
- Lint/format: `python -m ruff check src tests run_*.py scripts && python -m ruff format --check src tests run_*.py scripts`

## Key Directories

- `src/qtr/` — Core library (backtest, data, strategies, tracking, utils, validation, etc.)
- `run_*.py` — Experiment runners for hypotheses H1+
- `tests/` — Test suite with hypothesis contracts and audits
- `*.md` — Handoff reports, execution logs, and discovery reports

## Notes

- Coverage is enforced at 100% for `src/qtr` (see `pyproject.toml`). The canonical coverage-gated run needs the editable install above; without it, `tests/test_generated_manifest_contract.py` skips and the 100% gate is not measured.
- The 7 `tests/test_gates_workflow.py` failures on the unmodified snapshot are the maintainer-gated workflow contract; a maintainer with workflows-scoped credentials applies `patches/0001-gates-workflow-contract-fix.patch`. With the patch applied, the canonical result is 5697 passed / 48 skipped / 0 failed at 100% coverage.
- Many experiment artifacts are committed; published numbers and gates are treated as frozen per handoff conventions.
