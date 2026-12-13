"""
Experiment tracking and reproducibility framework.

Logs experiments to JSONL files with full reproducibility metadata.
"""

import hashlib
import json
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from loguru import logger

from qtr.utils.config import config_path, get_config


@dataclass
class ExperimentMetadata:
    """Metadata for experiment reproducibility."""

    experiment_id: str
    name: str
    description: str
    timestamp: str
    git_commit: str
    git_dirty: bool
    python_version: str
    dependencies: dict[str, str]
    random_seeds: dict[str, int]
    config: dict[str, Any]
    data_sources: dict[str, Any]
    compute_budget: dict[str, Any]


@dataclass
class ExperimentResult:
    """Container for experiment results."""

    metadata: ExperimentMetadata
    metrics: dict[str, float]
    artifacts: dict[str, str]  # artifact_name -> file_path
    status: str  # "completed", "failed", "running"
    error: str | None = None


class ExperimentTracker:
    """
    Tracks experiments with full reproducibility metadata.

    Stores:
    - Experiment metadata (code version, data versions, seeds, config)
    - Metrics (JSON-serializable)
    - Artifact references (file paths with hashes)
    """

    def __init__(self, log_dir: Path | None = None):
        # Same nested-vs-flat resolution as ``DataCache``: ``tracking.log_dir``
        # is nested in the loaded config, so a literal ``"tracking.log_dir"``
        # lookup never saw it and every run wrote to ``.experiments`` even
        # when the operator had configured another directory.
        self.log_dir = log_dir or config_path(get_config(), "tracking.log_dir", ".experiments")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.current_experiment: ExperimentMetadata | None = None
        self.current_results: dict[str, Any] = {}
        self.current_artifacts: dict[str, str] = {}

    def start_experiment(
        self,
        name: str,
        description: str = "",
        config: dict[str, Any] | None = None,
        data_sources: dict[str, Any] | None = None,
        compute_budget: dict[str, Any] | None = None,
        random_seeds: dict[str, int] | None = None,
    ) -> str:
        """Start a new experiment and return experiment ID."""
        # Generate experiment ID
        timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        exp_id = f"exp_{timestamp.replace(':', '-').replace('.', '-')}"

        # Get git info
        git_commit, git_dirty = self._get_git_info()

        # Get dependencies
        dependencies = self._get_dependencies()

        # Default seeds
        if random_seeds is None:
            random_seeds = {
                "numpy": 42,
                "python": 42,
            }

        metadata = ExperimentMetadata(
            experiment_id=exp_id,
            name=name,
            description=description,
            timestamp=timestamp,
            git_commit=git_commit,
            git_dirty=git_dirty,
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            dependencies=dependencies,
            random_seeds=random_seeds,
            config=config or {},
            data_sources=data_sources or {},
            compute_budget=compute_budget or {},
        )

        self.current_experiment = metadata
        self.current_results = {}
        self.current_artifacts = {}

        logger.info(f"Started experiment: {exp_id} ({name})")
        return exp_id

    def log_metric(self, name: str, value: float, step: int | None = None) -> None:
        """Log a single metric."""
        if self.current_experiment is None:
            raise RuntimeError("No active experiment. Call start_experiment() first.")

        key = f"{name}" + (f"_step{step}" if step is not None else "")
        self.current_results[key] = value

    def log_metrics(self, metrics: dict[str, float], step: int | None = None) -> None:
        """Log multiple metrics at once."""
        for name, value in metrics.items():
            self.log_metric(name, value, step)

    def log_artifact(
        self, name: str, file_path: Path, metadata: dict[str, Any] | None = None
    ) -> str:
        """Log an artifact file, return its hash."""
        if self.current_experiment is None:
            raise RuntimeError("No active experiment. Call start_experiment() first.")

        # ``name`` is a caller-supplied artifact label, not a path: it is
        # embedded in the in-memory artifact key and in the sidecar metadata
        # filename (``{name}_{hash}.meta.json``) under ``log_dir``. Writing it
        # verbatim allowed traversal/absolute names to escape ``log_dir`` when a
        # sidecar was written (and to pollute the log namespace otherwise) — the
        # same path-traversal class already pinned on ``Experiment``. Constrain
        # the derived sidecar target to ``log_dir``; a plain name is unchanged.
        log_dir = self.log_dir.resolve()
        artifact_dir = (log_dir / "artifacts" / self.current_experiment.experiment_id).resolve()
        sidecar_probe = (log_dir / f"{name}_probe.meta.json").resolve()
        if not sidecar_probe.is_relative_to(log_dir) or not (
            artifact_dir / f"{name}.parquet"
        ).is_relative_to(artifact_dir):
            raise ValueError(
                f"artifact name {name!r} escapes the log directory; pass a plain name, not a path"
            )

        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Artifact not found: {file_path}")

        # Compute hash
        with open(file_path, "rb") as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()[:16]

        # Store with hash in name for deduplication
        artifact_name = f"{name}_{file_hash}"
        self.current_artifacts[artifact_name] = str(file_path)

        # Save metadata if provided
        if metadata:
            meta_path = (self.log_dir / f"{artifact_name}.meta.json").resolve()
            with open(meta_path, "w") as f:
                # ``default=str`` mirrors ``_save_experiment`` and the
                # ``Experiment`` metadata writers: sidecar metadata may carry
                # non-JSON-serializable values (numpy scalars/arrays, datetimes,
                # Paths) and must degrade to their string form rather than
                # abort the write and lose the artifact record.
                json.dump(metadata, f, indent=2, default=str)

        logger.debug(f"Logged artifact: {artifact_name}")
        return file_hash

    def log_dataframe(
        self, name: str, df: pd.DataFrame, metadata: dict[str, Any] | None = None
    ) -> str:
        """Log a DataFrame as parquet artifact."""
        if self.current_experiment is None:
            raise RuntimeError("No active experiment. Call start_experiment() first.")

        artifact_dir = self.log_dir / "artifacts" / self.current_experiment.experiment_id
        artifact_dir.mkdir(parents=True, exist_ok=True)

        # ``name`` is a caller-supplied label: the parquet file is written under
        # ``artifact_dir`` and ``log_artifact`` writes a metadata sidecar under
        # ``log_dir``. Refuse a name that would resolve either target outside its
        # containing directory (traversal/absolute), the same class pinned on
        # ``Experiment.record_artifact``. A plain name is unchanged.
        artifact_dir_resolved = artifact_dir.resolve()
        file_path = (artifact_dir / f"{name}.parquet").resolve()
        log_dir_resolved = self.log_dir.resolve()
        sidecar_probe = (self.log_dir / f"{name}_probe.meta.json").resolve()
        if not file_path.is_relative_to(artifact_dir_resolved) or not sidecar_probe.is_relative_to(
            log_dir_resolved
        ):
            raise ValueError(
                f"artifact name {name!r} escapes the log directory; pass a plain name, not a path"
            )

        # A duplicated column label cannot be written to parquet: the engine
        # already canonicalizes both panels' columns (keep first) on entry to
        # ``run_backtest`` for exactly this class (a repeated ticker in a
        # universe, an overlapping benchmark/universe concatenation, or a
        # cached/vendor frame written with a repeated column), and
        # ``non_positive_prices`` screens by position for the same reason.
        # Every runner logs its price/volume/result panel through this method
        # *before* the engine sees it, so without the same guard here the
        # tracking layer crashes (``ValueError: Duplicate column names found``)
        # on a panel the engine would otherwise have accepted. Canonicalize
        # once (keep first) so a repeated label is a no-op and a clean frame is
        # bit-identical.
        if df.columns.has_duplicates:
            df = df.iloc[:, ~df.columns.duplicated(keep="first")]

        # A duplicated index label (reachable from overlapping vendor/cache
        # windows or manual panel construction) makes the logged artifact
        # diverge from what the engine sees: ``run_backtest`` canonicalizes
        # both prices and signals (keep-first, sorted) on entry. Canonicalize
        # here so the logged artifact matches the engine's input exactly. A
        # unique-but-unsorted DatetimeIndex is the same class: the engine
        # sorts it too (a reversed, out-of-order concatenation would otherwise
        # be logged newest-first while the engine compounds oldest-first).
        # A sorted index and a non-datetime index are unchanged.
        if df.index.has_duplicates or (
            isinstance(df.index, pd.DatetimeIndex) and not df.index.is_monotonic_increasing
        ):
            df = df[~df.index.duplicated(keep="first")].sort_index()

        df.to_parquet(file_path)

        # Copy the caller's dict rather than mutating it in place. The schema
        # keys below belong to THIS artifact; writing them into the caller's
        # dict leaks them into every later call that reuses the same dict (a
        # subsequent ``log_artifact`` sidecar would then record a DataFrame's
        # shape/columns/dtypes against a non-DataFrame artifact).
        meta = dict(metadata) if metadata else {}
        meta.update(
            {
                "shape": df.shape,
                "columns": df.columns.tolist(),
                "dtypes": {str(k): str(v) for k, v in df.dtypes.to_dict().items()},
                "index_type": str(df.index.dtype),
            }
        )

        return self.log_artifact(name, file_path, meta)

    def finish_experiment(
        self, status: str = "completed", error: str | None = None
    ) -> ExperimentResult:
        """Finish the current experiment and persist results."""
        if self.current_experiment is None:
            raise RuntimeError("No active experiment.")

        result = ExperimentResult(
            metadata=self.current_experiment,
            metrics=self.current_results,
            artifacts=self.current_artifacts,
            status=status,
            error=error,
        )

        # Save experiment record
        self._save_experiment(result)

        logger.info(f"Finished experiment: {self.current_experiment.experiment_id} ({status})")
        self.current_experiment = None
        return result

    def _save_experiment(self, result: ExperimentResult) -> None:
        """Save experiment to JSONL log."""
        log_file = self.log_dir / "experiments.jsonl"

        record = {
            "metadata": asdict(result.metadata),
            "metrics": result.metrics,
            "artifacts": result.artifacts,
            "status": result.status,
            "error": result.error,
        }

        with open(log_file, "a") as f:
            f.write(json.dumps(record, default=str) + "\n")

    def _get_git_info(self) -> tuple[str, bool]:
        """Get current git commit and dirty status.

        ``git_dirty`` records whether the working tree differs from HEAD in
        ANY way that would invalidate reproducibility: modified tracked
        files, deleted files, OR untracked files. The previous probe
        (``git diff --quiet``) only inspects *tracked* working-tree changes,
        so an experiment that wrote a new artifact into an untracked
        directory (e.g. ``.experiments/artifacts/<exp_id>/``) would be
        stamped ``git_dirty=False`` even though the artifact was not
        committed -- the exact reproducibility failure the flag exists to
        warn about. ``git status --porcelain`` reports untracked files
        (``??`` prefix) as well, so any non-empty output means dirty.
        """
        try:
            commit = (
                subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL)
                .decode()
                .strip()
            )
            status = (
                subprocess.check_output(["git", "status", "--porcelain"], stderr=subprocess.DEVNULL)
                .decode()
                .strip()
            )
            dirty = len(status) > 0
            return commit, dirty
        except Exception:  # noqa: BLE001 -- git unavailable outside a repo; degrade gracefully
            return "unknown", False

    def _get_dependencies(self) -> dict[str, str]:
        """Get installed package versions.

        Uses the stdlib ``importlib.metadata`` API (no third-party
        dependency). Falls back to an empty dict if metadata is unavailable
        so experiment tracking degrades gracefully.
        """
        try:
            from importlib.metadata import distributions

            return {
                (dist.metadata.get("Name") or "").lower(): dist.version
                for dist in distributions()
                if dist.metadata.get("Name")
            }
        except Exception:  # noqa: BLE001 -- metadata unavailable; degrade gracefully
            return {}

    def load_experiment(self, experiment_id: str) -> ExperimentResult | None:
        """Load a previous experiment by ID.

        Malformed or incomplete lines are skipped so a partial/interleaved append
        (e.g. a mid-write crash) does not make the whole log unreadable.
        """
        log_file = self.log_dir / "experiments.jsonl"
        if not log_file.exists():
            return None

        with open(log_file) as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    if record["metadata"]["experiment_id"] == experiment_id:
                        return ExperimentResult(
                            metadata=ExperimentMetadata(**record["metadata"]),
                            metrics=record.get("metrics", {}),
                            artifacts=record.get("artifacts", {}),
                            status=record.get("status", "unknown"),
                            error=record.get("error"),
                        )
                except Exception:  # noqa: BLE001 -- tolerate partial/corrupt lines
                    continue
        return None

    def list_experiments(self, limit: int = 100) -> list[dict[str, Any]]:
        """List recent experiments.

        Malformed or incomplete lines are skipped so a partial/interleaved append
        does not make the whole log unreadable.
        """
        log_file = self.log_dir / "experiments.jsonl"
        if not log_file.exists():
            return []

        experiments = []
        with open(log_file) as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    meta = record["metadata"]
                    experiments.append(
                        {
                            "experiment_id": meta["experiment_id"],
                            "name": meta["name"],
                            "timestamp": meta["timestamp"],
                            "status": record.get("status", "unknown"),
                            "metrics": record.get("metrics", {}),
                        }
                    )
                except Exception:  # noqa: BLE001 -- tolerate partial/corrupt lines
                    continue

        return sorted(experiments, key=lambda x: x["timestamp"], reverse=True)[:limit]


def get_tracker() -> ExperimentTracker:
    """Singleton experiment tracker."""
    if not hasattr(get_tracker, "_instance"):
        get_tracker._instance = ExperimentTracker()
    return get_tracker._instance


class Experiment:
    """Simple experiment interface for artifact and metadata logging."""

    def __init__(self, name: str, base_dir: Path | None = None):
        self.name = name
        self.base_dir = Path(base_dir) if base_dir else Path.cwd() / "experiments"
        base_dir_resolved = self.base_dir.resolve()
        artifact_dir = (self.base_dir / name / "artifacts").resolve()
        metadata_dir = (self.base_dir / name / "metadata").resolve()
        if not artifact_dir.is_relative_to(base_dir_resolved) or not metadata_dir.is_relative_to(
            base_dir_resolved
        ):
            raise ValueError(
                f"experiment name {name!r} escapes the base directory; "
                "pass a plain name, not a path"
            )
        self.artifact_dir = artifact_dir
        self.metadata_dir = metadata_dir
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_path = self.metadata_dir / "metadata.json"
        if not self.metadata_path.exists():
            with open(self.metadata_path, "w") as f:
                json.dump({}, f)

    def record_artifact(self, filename: str, data: Any) -> Path:
        # ``filename`` is a caller-supplied artifact name, not a path: writing
        # it verbatim allowed ``../evil.txt`` (or an absolute path) to resolve
        # outside ``artifact_dir`` and overwrite arbitrary locations the process
        # can write. That is a path-traversal defect at the artifact boundary,
        # reachable from any runner that forwards an untrusted name. Constrain
        # the write to ``artifact_dir`` by refusing a name that escapes it after
        # resolution; a plain filename (the only supported shape) is unchanged.
        artifact_dir = self.artifact_dir.resolve()
        path = (self.artifact_dir / filename).resolve()
        if not path.is_relative_to(artifact_dir):
            raise ValueError(
                f"artifact filename {filename!r} escapes the artifact directory; "
                "pass a plain filename, not a path"
            )
        if isinstance(data, pd.DataFrame):
            # Mirror ``ExperimentTracker.log_dataframe`` / engine policy:
            # duplicated column labels are reachable from real panels (repeated
            # ticker, overlapping concatenation, cached/vendor frame) and parquet
            # refuses them. Canonicalize once (keep first) so a clean/unique frame
            # is bit-identical and a duplicated-label frame degrades instead of
            # crashing the runner at the artifact-write boundary.
            if data.columns.has_duplicates:
                data = data.iloc[:, ~data.columns.duplicated(keep="first")]
            if filename.endswith(".csv"):
                data.to_csv(path, index=False)
            else:
                data.to_parquet(path, index=False)
            return path
        if isinstance(data, (dict, list)):
            with open(path, "w") as f:
                json.dump(data, f, default=str)
            return path
        if isinstance(data, str):
            with open(path, "w") as f:
                f.write(data)
            return path
        if isinstance(data, bytes):
            with open(path, "wb") as f:
                f.write(data)
            return path
        with open(path, "w") as f:
            json.dump(data, f, default=str)
        return path

    def log_metadata(self, **kwargs) -> None:
        meta = self.load_metadata()
        meta.update(kwargs)
        with open(self.metadata_path, "w") as f:
            json.dump(meta, f, default=str)

    def log_params(self, params: dict[str, Any]) -> None:
        meta = self.load_metadata()
        meta["params"] = params
        with open(self.metadata_path, "w") as f:
            json.dump(meta, f, default=str)

    def log_results(self, results: dict[str, Any]) -> None:
        meta = self.load_metadata()
        meta["results"] = results
        with open(self.metadata_path, "w") as f:
            json.dump(meta, f, default=str)

    def load_metadata(self) -> dict[str, Any]:
        try:
            with open(self.metadata_path) as f:
                record = json.load(f)
        except Exception:  # noqa: BLE001 -- corrupt/absent metadata is a miss
            return {}

        # A metadata file that parses as valid JSON but is not a mapping is just
        # as unusable as one that does not parse: ``log_metadata`` / ``log_params``
        # / ``log_results`` all do ``meta.update(...)`` or ``meta["..."] = ...``,
        # so a list, a string or a number left on disk by an older writer, a
        # hand-edited file, or a concurrent process raises out of every method
        # that treats this constructor as infallible. The previous handler only
        # caught the parse failure, so a file holding ``[1, 2, 3]`` returned the
        # list verbatim and the next ``log_metadata`` call crashed with
        # ``AttributeError: 'list' object has no attribute 'update'`` -- a
        # reproduced, runner-reachable defect (the metadata directory is created
        # by this class itself and is writable by anything that can write the
        # base directory). Fail closed to the empty dict, the same tuple the
        # parse-failure path returns, so a caller reading the metadata sees "no
        # recorded metadata" rather than a non-dict or an exception. A file that
        # is already a mapping is returned bit-identically.
        if not isinstance(record, dict):
            return {}
        return record

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return None


def create_experiment(name: str, base_dir: Path | None = None) -> Experiment:
    return Experiment(name, base_dir=base_dir)


@dataclass
class DataSummary:
    """Summary of data used in the experiment."""

    tickers: list[str]
    rows: int
    start: str
    end: str
    train_end: str
    val_end: str
    oos_rows: int
    note: str = ""


@dataclass
class SelectionSummary:
    """Summary of parameter selection method."""

    method: str
    folds: int
    train_score: float


@dataclass
class MetricsSummary:
    """Summary of key metrics."""

    sharpe: float
    profit_factor: float
    max_drawdown: float
    trades: int
    periods: int
    total_return: float
    worst_regime_rolling252_sharpe: float


@dataclass
class AblationSummary:
    """Summary of ablation results."""

    random_signal_oos: MetricsSummary | None = None
    inverse_signal_oos: MetricsSummary | None = None


@dataclass
class GateResult:
    """Result of a single gate evaluation."""

    threshold: float
    achieved: float
    passed: bool


@dataclass
class ExperimentSummary:
    """Standardized experiment summary schema.

    This schema is the frozen contract for all experiment runners.
    See EXPERIMENT_ARTIFACT_AUDIT.md for the full specification.
    """

    experiment_id: str
    experiment_name: str
    nf_id: str
    hypothesis_id: str
    timestamp_utc: str
    runtime_seconds: float
    data: DataSummary
    selected_params: dict[str, float | int]
    selection: SelectionSummary
    oos_val_test: MetricsSummary
    benchmark_buy_hold_spy_oos: MetricsSummary
    ablations: AblationSummary
    gates: dict[str, GateResult]
    gates_passed: int
    gates_total: int
    verdict: str
    verdict_reason: str
    perturbation_min_ratio: float
    walk_forward_stability_ratio: float
    information_ratio_vs_buy_hold: float
    benchmark_p_value: float
    src_qtr_changed: bool


def emit_summary(summary: ExperimentSummary, output_path: Path) -> None:
    """Write a standardized ExperimentSummary to a JSON file.

    Args:
        summary: The ExperimentSummary dataclass instance.
        output_path: Path to write the summary.json file.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(asdict(summary), f, indent=2, default=str)
    logger.debug(f"Emitted standardized summary to {output_path}")
