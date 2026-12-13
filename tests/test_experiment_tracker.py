import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qtr.tracking.experiment import ExperimentTracker, get_tracker


def test_tracker_start_and_finish(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    eid = t.start_experiment("exp", description="d", config={"a": 1})
    assert eid.startswith("exp_")
    assert t.current_experiment is not None
    r = t.finish_experiment()
    assert r.status == "completed"
    assert t.current_experiment is None
    assert (tmp_path / "logs" / "experiments.jsonl").exists()


def test_log_metric_requires_experiment(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    with pytest.raises(RuntimeError):
        t.log_metric("m", 1.0)


def test_log_dataframe_requires_experiment(tmp_path):
    """``log_dataframe`` must fail with the same clear ``RuntimeError`` as its
    sibling logging methods when no experiment is active.

    It dereferences ``self.current_experiment.experiment_id`` to build the
    artifact directory, so without a guard it would raise an opaque
    ``AttributeError`` (NoneType) instead of the documented contract error.
    """
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    with pytest.raises(RuntimeError):
        t.log_dataframe("df", pd.DataFrame({"x": [1, 2]}))


def test_log_metric_and_metrics(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    t.log_metric("m", 1.0)
    t.log_metrics({"a": 2.0, "b": 3.0}, step=1)
    r = t.finish_experiment()
    assert "m" in r.metrics
    assert "a_step1" in r.metrics


def test_log_artifact_missing(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    with pytest.raises(FileNotFoundError):
        t.log_artifact("a", tmp_path / "nope.txt")
    t.finish_experiment(status="failed")


def test_log_artifact(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    p = tmp_path / "f.txt"
    p.write_text("hi")
    h = t.log_artifact("a", p, metadata={"x": 1})
    assert isinstance(h, str)
    r = t.finish_experiment()
    assert any("a_" in k for k in r.artifacts)


def test_log_dataframe(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    df = pd.DataFrame({"x": [1, 2]})
    h = t.log_dataframe("df", df)
    assert isinstance(h, str)
    t.finish_experiment()


def test_log_dataframe_deduplicates_columns_before_writing(tmp_path):
    """A repeated column label must not crash the tracking layer.

    Every runner logs its price/volume/result panel through
    ``log_dataframe`` *before* the engine sees it. The engine canonicalizes
    both panels' columns (keep first) on entry to ``run_backtest`` and
    ``non_positive_prices`` screens by position, both for exactly this class
    (a repeated ticker in a universe, an overlapping benchmark/universe
    concatenation, or a cached/vendor frame with a repeated column). Without
    the same guard here ``DataFrame.to_parquet`` raises
    ``ValueError: Duplicate column names found`` on a panel the engine would
    otherwise have accepted. Pin the keep-first canonicalization, the written
    frame, and the schema sidecar.
    """
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    df = pd.DataFrame([[1.0, 999.0, 2.0], [3.0, 4.0, 5.0]], columns=["A", "A", "B"])
    h = t.log_dataframe("dup", df)

    written = pd.read_parquet(
        t.log_dir / "artifacts" / t.current_experiment.experiment_id / "dup.parquet"
    )
    assert list(written.columns) == ["A", "B"]
    assert written["A"].tolist() == [1.0, 3.0]

    meta_path = t.log_dir / f"dup_{h}.meta.json"

    meta = json.loads(meta_path.read_text())
    assert meta["columns"] == ["A", "B"]
    assert meta["shape"] == [2, 2]
    t.finish_experiment()


def test_log_dataframe_deduplicates_index_before_writing(tmp_path):
    """A duplicated index label must not diverge from the engine's canonicalization.

    Every runner logs its price/volume/result panel through ``log_dataframe``
    *before* the engine sees it. The engine canonicalizes both prices and
    signals (keep-first, sorted) on entry to ``run_backtest`` for exactly this
    class (an overlapping vendor window, a cache entry written before dedup, or
    a manually concatenated panel). Without the same guard here the logged
    artifact would carry the duplicate index while the engine operates on the
    deduplicated panel, creating an inconsistency between the artifact and the
    actual backtest input. Pin the keep-first + sort canonicalization so the
    logged artifact matches the engine's view exactly. A unique index is a
    no-op.
    """
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    # Create a DataFrame with a duplicated timestamp (reachable from overlapping
    # vendor windows or manual concat)
    index = pd.date_range("2020-01-01", periods=10, freq="D")
    index = index.insert(5, index[5])  # duplicate one bar
    df = pd.DataFrame(
        {"A": np.arange(11, dtype=float), "B": np.arange(11, dtype=float) * 2},
        index=index,
    )
    assert df.index.has_duplicates
    h = t.log_dataframe("dup_idx", df)

    written = pd.read_parquet(
        t.log_dir / "artifacts" / t.current_experiment.experiment_id / "dup_idx.parquet"
    )
    # Index should be deduplicated (keep-first) and sorted
    assert not written.index.has_duplicates
    assert written.index.is_monotonic_increasing
    # Should match engine's canonicalization exactly
    expected = df[~df.index.duplicated(keep="first")].sort_index()
    pd.testing.assert_frame_equal(written, expected, check_freq=False)

    meta_path = t.log_dir / f"dup_idx_{h}.meta.json"
    meta = json.loads(meta_path.read_text())
    assert meta["shape"] == [10, 2]
    assert meta["index_type"].startswith("datetime64")
    t.finish_experiment()


def test_log_dataframe_unique_index_untouched(tmp_path):
    """The index dedup guard is a no-op on a clean frame: bit-identical write."""
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    df = pd.DataFrame(
        {"A": [1.0, 2.0, 3.0], "B": [4.0, 5.0, 6.0]},
        index=pd.date_range("2020-01-01", periods=3, freq="D"),
    )
    h = t.log_dataframe("clean_idx", df)

    written = pd.read_parquet(
        t.log_dir / "artifacts" / t.current_experiment.experiment_id / "clean_idx.parquet"
    )
    pd.testing.assert_frame_equal(written, df, check_freq=False)
    meta_path = t.log_dir / f"clean_idx_{h}.meta.json"
    meta = json.loads(meta_path.read_text())
    assert meta["shape"] == [3, 2]
    assert meta["index_type"].startswith("datetime64")
    t.finish_experiment()


def test_log_dataframe_sorts_unique_unsorted_datetime_index_before_writing(tmp_path):
    """A unique-but-unsorted (descending) index must match the engine's sorting.

    The engine sorts a non-monotonic DatetimeIndex even without duplicates,
    so without the same guard the logged artifact would be newest-first
    while the engine compounds oldest-first -- the logged artifact would not
    match the engine's input, contrary to this method's contract.
    """
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    ascending = pd.DataFrame(
        {"A": np.arange(10, dtype=float), "B": np.arange(10, dtype=float) * 2},
        index=pd.date_range("2020-01-01", periods=10, freq="D"),
    )
    df = ascending.iloc[::-1].copy()
    assert not df.index.is_monotonic_increasing
    assert df.index.is_unique
    h = t.log_dataframe("desc_idx", df)

    written = pd.read_parquet(
        t.log_dir / "artifacts" / t.current_experiment.experiment_id / "desc_idx.parquet"
    )
    assert written.index.is_monotonic_increasing
    pd.testing.assert_frame_equal(written, ascending, check_freq=False)

    meta_path = t.log_dir / f"desc_idx_{h}.meta.json"
    meta = json.loads(meta_path.read_text())
    assert meta["shape"] == [10, 2]
    t.finish_experiment()


def test_log_dataframe_unique_columns_are_untouched(tmp_path):
    """The dedup guard is a no-op on a clean frame: bit-identical write."""
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    df = pd.DataFrame({"A": [1.0, 2.0], "B": [3.0, 4.0]})
    h = t.log_dataframe("clean", df)

    written = pd.read_parquet(
        t.log_dir / "artifacts" / t.current_experiment.experiment_id / "clean.parquet"
    )
    pd.testing.assert_frame_equal(written, df)
    meta_path = t.log_dir / f"clean_{h}.meta.json"

    meta = json.loads(meta_path.read_text())
    assert meta["columns"] == ["A", "B"]
    assert meta["shape"] == [2, 2]
    t.finish_experiment()


def test_log_dataframe_pre_fix_duplicate_columns_crash(tmp_path):
    """Behavioural negative control: the bare parquet write raises.

    Reconstructs the pre-fix ``df.to_parquet`` over a duplicated-label frame
    and requires it to raise ``ValueError``, proving the dedup guard is what
    makes the path safe rather than merely lucky.
    """
    df = pd.DataFrame([[1.0, 999.0, 2.0]], columns=["A", "A", "B"])
    with pytest.raises(ValueError, match="Duplicate column names"):
        df.to_parquet(tmp_path / "raw.parquet")


def test_log_dataframe_does_not_mutate_caller_metadata(tmp_path):
    """The caller's metadata dict must survive ``log_dataframe`` unchanged.

    ``log_dataframe`` augments the sidecar with the frame's schema
    (``shape``/``columns``/``dtypes``/``index_type``). Those keys belong to
    this artifact only; writing them into the caller's dict in place would
    leak them into any later call that reuses the same dict (for example a
    subsequent ``log_artifact`` sidecar would record a DataFrame's schema
    against a non-DataFrame artifact).
    """
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    caller_meta = {"tag": "runner"}
    t.log_dataframe("df", pd.DataFrame({"x": [1, 2]}), metadata=caller_meta)
    assert caller_meta == {"tag": "runner"}
    t.log_dataframe("other", pd.DataFrame({"y": [1, 2, 3]}), metadata=caller_meta)
    assert caller_meta == {"tag": "runner"}
    t.finish_experiment()


def test_finish_without_experiment(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    with pytest.raises(RuntimeError):
        t.finish_experiment()


def test_load_experiment(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    eid = t.start_experiment("exp")
    t.log_metric("m", 5.0)
    t.finish_experiment()
    loaded = t.load_experiment(eid)
    assert loaded is not None
    assert loaded.metrics["m"] == 5.0


def test_load_missing(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    assert t.load_experiment("nope") is None


def test_list_experiments(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    t.finish_experiment()
    assert len(t.list_experiments()) == 1


def test_get_tracker_singleton():
    a = get_tracker()
    b = get_tracker()
    assert a is b


def test_experiment_context_and_artifacts(tmp_path):
    from qtr.tracking.experiment import Experiment, create_experiment

    exp = Experiment("testexp", base_dir=tmp_path)
    exp.record_artifact("data.csv", pd.DataFrame({"a": [1, 2]}))
    exp.record_artifact("data.parquet", pd.DataFrame({"a": [1, 2]}))
    exp.record_artifact("meta.json", {"k": "v"})
    exp.record_artifact("text.txt", "hello")
    exp.record_artifact("bin.bin", b"bytes")
    exp.record_artifact("other.obj", {"nested": 1})  # dict again
    exp.log_metadata(key="value")
    exp.log_params({"p": 1})
    exp.log_results({"r": 0.5})
    meta = exp.load_metadata()
    assert meta["key"] == "value"
    assert meta["params"]["p"] == 1
    assert meta["results"]["r"] == 0.5

    with create_experiment("ctx", base_dir=tmp_path) as ex:
        assert ex is not None


def test_experiment_load_metadata_corrupt(tmp_path):
    from qtr.tracking.experiment import Experiment

    exp = Experiment("bad", base_dir=tmp_path)
    exp.metadata_path.write_text("not valid json")
    assert exp.load_metadata() == {}


def test_log_artifact_no_experiment(tmp_path):
    import pytest

    from qtr.tracking.experiment import ExperimentTracker

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    p = tmp_path / "x.txt"
    p.write_text("hi")
    with pytest.raises(RuntimeError):
        t.log_artifact("a", p)


def test_load_experiment_no_match(tmp_path):
    # line 267: load_experiment returns None when the log exists but has no matching ID
    from qtr.tracking.experiment import ExperimentTracker

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    eid = t.start_experiment("exp")
    t.finish_experiment()
    assert t.load_experiment(eid) is not None
    assert t.load_experiment("does_not_exist") is None


def test_list_experiments_no_logfile(tmp_path):
    # line 273: list_experiments returns [] when the JSONL log does not exist
    from qtr.tracking.experiment import ExperimentTracker

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    assert t.list_experiments() == []


def _good_record(experiment_id="e1", ts="2020-01-01T00:00:00Z"):
    return {
        "metadata": {
            "experiment_id": experiment_id,
            "name": "n",
            "description": "",
            "timestamp": ts,
            "git_commit": "",
            "git_dirty": False,
            "python_version": "3",
            "dependencies": {},
            "random_seeds": {},
            "config": {},
            "data_sources": {},
            "compute_budget": {},
        },
        "metrics": {},
        "artifacts": {},
        "status": "completed",
        "error": None,
    }


def test_load_and_list_skip_malformed_and_incomplete_lines(tmp_path):
    """A partial/corrupt JSONL line must not prevent reading valid records."""

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.log_dir.mkdir(parents=True, exist_ok=True)
    log = t.log_dir / "experiments.jsonl"
    good1 = _good_record("e1", "2020-01-01T00:00:00Z")
    good2 = _good_record("e2", "2020-01-02T00:00:00Z")
    bad_incomplete = {"metadata": {"experiment_id": "bad"}}
    log.write_text(
        json.dumps(good1)
        + "\n{bad json\n"
        + json.dumps(bad_incomplete)
        + "\n"
        + json.dumps(good2)
        + "\n\n"
    )
    loaded = t.load_experiment("e2")
    assert loaded is not None
    assert loaded.metadata.experiment_id == "e2"
    listed = t.list_experiments()
    assert [e["experiment_id"] for e in listed] == ["e2", "e1"]


def test_load_experiment_skips_blank_lines(tmp_path):
    """A blank line must not abort the ``load_experiment`` scan.

    ``load_experiment`` returns as soon as it matches, so the trailing blank
    line of a malformed/partial log is only reached by ``list_experiments``
    (which scans the whole file). The ``if not line: continue`` guard on the
    *load* path is therefore exercised only by a blank line that precedes the
    match or by a scan that matches nothing. Pin both: a leading blank line
    (a mid-write gap, or a hand-edited log) must not stop the scan from
    reaching a valid record, and a blank line on a no-match scan must still
    return ``None`` rather than raising.
    """

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.log_dir.mkdir(parents=True, exist_ok=True)
    log = t.log_dir / "experiments.jsonl"
    log.write_text("\n" + json.dumps(_good_record("e1")) + "\n")
    assert t.load_experiment("e1") is not None
    assert t.load_experiment("missing") is None


def test_record_artifact_fallback_unknown_type(tmp_path):
    # lines 335-337: record_artifact falls back to JSON-serializing unknown types
    from qtr.tracking.experiment import Experiment

    exp = Experiment("fallback", base_dir=tmp_path)
    p = exp.record_artifact("num", 42)
    assert p.exists()
    assert p.read_text() == "42"


def test_record_artifact_non_serializable_data_degrades(tmp_path):
    # Non-JSON-serializable objects must not crash record_artifact; they are
    # coerced via str(), mirroring log_metadata/log_params/log_results.
    from qtr.tracking.experiment import Experiment

    exp = Experiment("nonserial", base_dir=tmp_path)

    class Weird:
        def __repr__(self):
            return "<weird>"

    p = exp.record_artifact("weird.json", Weird())
    assert p.exists()
    assert p.read_text() == '"<weird>"'

    p = exp.record_artifact("set.json", {1, 2, 3})
    assert p.exists()
    import json as _json

    assert _json.loads(p.read_text()) == str({1, 2, 3})


def test_tracker_git_and_deps_exception(tmp_path, monkeypatch):
    # Simulate git failure. _get_git_info now shells out via
    # subprocess.check_output (rev-parse + status --porcelain), so the
    # failure path is driven through that call.
    import subprocess

    from qtr.tracking.experiment import ExperimentTracker

    orig = subprocess.check_output

    def bad_output(*args, **kwargs):
        raise RuntimeError("git fail")

    monkeypatch.setattr(subprocess, "check_output", bad_output)
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    commit, dirty = t._get_git_info()
    assert commit == "unknown"
    assert dirty is False
    monkeypatch.setattr(subprocess, "check_output", orig)

    # Simulate importlib.metadata failure
    import sys

    # remove if exists
    if "importlib.metadata" in sys.modules:
        del sys.modules["importlib.metadata"]

    # monkeypatch import
    import builtins

    real_import = builtins.__import__

    def bad_import(name, *args, **kwargs):
        if name == "importlib.metadata":
            raise ImportError("nope")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", bad_import)
    t2 = ExperimentTracker(log_dir=tmp_path / "logs2")
    deps = t2._get_dependencies()
    assert deps == {}
    monkeypatch.setattr(builtins, "__import__", real_import)


def test_git_dirty_detects_untracked_artifacts(tmp_path, monkeypatch):
    """git_dirty must be True when the working tree has UNTRACKED files.

    The previous probe (``git diff --quiet``) only inspects tracked
    working-tree changes, so an experiment that wrote a new artifact into
    an untracked directory would be stamped ``git_dirty=False`` even
    though the artifact was never committed -- the exact reproducibility
    failure the flag exists to warn about.
    """
    import subprocess

    from qtr.tracking.experiment import ExperimentTracker

    # Build a real, clean git repo in tmp_path.
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "config", "user.email", "t@t.com"], check=True)
    subprocess.run(["git", "config", "user.name", "t"], check=True)
    (repo / "tracked.txt").write_text("a")
    subprocess.run(["git", "add", "tracked.txt"], check=True)
    subprocess.run(["git", "commit", "-qm", "init"], check=True)

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    commit, dirty = t._get_git_info()
    assert commit != "unknown"
    assert dirty is False  # clean tree

    # Write an UNTRACKED artifact (the reproducibility-invalidating
    # condition: a new experiment artifact not committed to HEAD).
    (repo / "experiments.jsonl").write_text('{"new": 1}\n')

    commit2, dirty2 = t._get_git_info()
    assert commit2 == commit  # HEAD unchanged
    assert dirty2 is True  # untracked file must register as dirty

    # Also confirm a MODIFIED tracked file still registers dirty.
    (repo / "tracked.txt").write_text("b")
    _commit3, dirty3 = t._get_git_info()
    assert dirty3 is True


def test_load_experiment_missing_error(tmp_path):

    from qtr.tracking.experiment import ExperimentTracker

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    eid = t.start_experiment("exp")
    t.finish_experiment()
    # Re-read the log file and add a record without error
    log = t.log_dir / "experiments.jsonl"
    # replace last line by one without error
    with open(log) as f:
        lines = f.readlines()
    if lines:
        rec = json.loads(lines[-1])
        rec["error"] = None
        rec["metadata"]["experiment_id"] = eid + "_2"
        lines[-1] = json.dumps(rec) + "\n"
    # also add one where error missing
    rec2 = rec.copy()
    rec2["metadata"]["experiment_id"] = eid + "_3"
    rec2.pop("error", None)
    lines.append(json.dumps(rec2) + "\n")
    with open(log, "w") as f:
        f.writelines(lines)
    loaded = t.load_experiment(eid + "_3")
    assert loaded is not None
    assert loaded.error is None


# ===========================================================================
# Coverage-gap closure: experiment.py branches
# ===========================================================================
def test_start_experiment_with_random_seeds(tmp_path):
    # branch 89->95: random_seeds is not None, so the default-seeds block is
    # skipped.
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp", random_seeds={"numpy": 7, "python": 7})
    assert t.current_experiment.random_seeds == {"numpy": 7, "python": 7}
    t.finish_experiment()


def test_log_artifact_without_metadata(tmp_path):
    # branch 150->155: metadata is falsy, so the metadata-write block is
    # skipped.
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    p = tmp_path / "f.txt"
    p.write_text("hi")
    h = t.log_artifact("a", p)  # no metadata argument
    assert isinstance(h, str)
    t.finish_experiment()


def test_experiment_existing_metadata_file(tmp_path):
    # branch 326->exit: metadata_path already exists, so the write block is
    # skipped.

    from qtr.tracking.experiment import Experiment

    base = tmp_path / "existing" / "existing"
    base.mkdir(parents=True)
    meta_path = base / "metadata" / "metadata.json"
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps({"pre": "existing"}))
    exp = Experiment("existing", base_dir=tmp_path / "existing")
    meta = exp.load_metadata()
    assert meta["pre"] == "existing"


# ===========================================================================
# ExperimentSummary dataclass and emit_summary helper
# ===========================================================================
def test_experiment_summary_dataclass_construction(tmp_path):
    """ExperimentSummary can be constructed with all required fields."""
    from qtr.tracking.experiment import (
        AblationSummary,
        DataSummary,
        ExperimentSummary,
        GateResult,
        MetricsSummary,
        SelectionSummary,
    )

    data = DataSummary(
        tickers=["SPY", "XLF"],
        rows=1000,
        start="2020-01-01",
        end="2024-01-01",
        train_end="2022-01-01",
        val_end="2023-01-01",
        oos_rows=250,
    )
    selection = SelectionSummary(method="walk_forward_sharpe", folds=4, train_score=1.2)
    oos = MetricsSummary(
        sharpe=1.1,
        profit_factor=1.4,
        max_drawdown=0.1,
        trades=60,
        periods=250,
        total_return=0.25,
        worst_regime_rolling252_sharpe=0.4,
    )
    bench = MetricsSummary(
        sharpe=0.9,
        profit_factor=1.2,
        max_drawdown=0.15,
        trades=250,
        periods=250,
        total_return=0.2,
        worst_regime_rolling252_sharpe=0.3,
    )
    ablations = AblationSummary(
        random_signal_oos=MetricsSummary(
            sharpe=0.1,
            profit_factor=1.0,
            max_drawdown=0.05,
            trades=50,
            periods=250,
            total_return=0.02,
            worst_regime_rolling252_sharpe=-0.1,
        ),
        inverse_signal_oos=MetricsSummary(
            sharpe=-0.2,
            profit_factor=0.9,
            max_drawdown=0.08,
            trades=50,
            periods=250,
            total_return=-0.03,
            worst_regime_rolling252_sharpe=-0.3,
        ),
    )
    gates = {
        "sharpe_ge_1": GateResult(threshold=1.0, achieved=1.1, passed=True),
        "trades_ge_50": GateResult(threshold=50.0, achieved=60.0, passed=True),
    }
    summary = ExperimentSummary(
        experiment_id="exp_2024-01-01T00-00-00Z",
        experiment_name="test_experiment",
        nf_id="NF-20240101-01",
        hypothesis_id="H100",
        timestamp_utc="2024-01-01T00:00:00Z",
        runtime_seconds=10.5,
        data=data,
        selected_params={"param1": 1.0, "param2": 5},
        selection=selection,
        oos_val_test=oos,
        benchmark_buy_hold_spy_oos=bench,
        ablations=ablations,
        gates=gates,
        gates_passed=2,
        gates_total=2,
        verdict="PASS",
        verdict_reason="All gates passed",
        perturbation_min_ratio=0.6,
        walk_forward_stability_ratio=0.8,
        information_ratio_vs_buy_hold=0.5,
        benchmark_p_value=0.03,
        src_qtr_changed=False,
    )
    assert summary.experiment_id == "exp_2024-01-01T00-00-00Z"
    assert summary.verdict == "PASS"
    assert summary.gates_passed == 2
    assert summary.gates_total == 2


def test_emit_summary_writes_valid_json(tmp_path):
    """emit_summary writes a valid JSON file with all fields."""
    from qtr.tracking.experiment import (
        AblationSummary,
        DataSummary,
        ExperimentSummary,
        GateResult,
        MetricsSummary,
        SelectionSummary,
        emit_summary,
    )

    data = DataSummary(
        tickers=["SPY"],
        rows=500,
        start="2020-01-01",
        end="2024-01-01",
        train_end="2022-01-01",
        val_end="2023-01-01",
        oos_rows=100,
    )
    selection = SelectionSummary(method="walk_forward_sharpe", folds=4, train_score=1.0)
    oos = MetricsSummary(
        sharpe=1.0,
        profit_factor=1.3,
        max_drawdown=0.12,
        trades=55,
        periods=100,
        total_return=0.15,
        worst_regime_rolling252_sharpe=0.35,
    )
    bench = MetricsSummary(
        sharpe=0.8,
        profit_factor=1.1,
        max_drawdown=0.14,
        trades=100,
        periods=100,
        total_return=0.12,
        worst_regime_rolling252_sharpe=0.25,
    )
    ablations = AblationSummary()
    gates = {
        "sharpe_ge_1": GateResult(threshold=1.0, achieved=1.0, passed=True),
    }
    summary = ExperimentSummary(
        experiment_id="exp_2024-01-01T00-00-00Z",
        experiment_name="test_experiment",
        nf_id="NF-20240101-01",
        hypothesis_id="H100",
        timestamp_utc="2024-01-01T00:00:00Z",
        runtime_seconds=5.0,
        data=data,
        selected_params={"vol_target": 0.15},
        selection=selection,
        oos_val_test=oos,
        benchmark_buy_hold_spy_oos=bench,
        ablations=ablations,
        gates=gates,
        gates_passed=1,
        gates_total=1,
        verdict="PASS",
        verdict_reason="All gates passed",
        perturbation_min_ratio=0.55,
        walk_forward_stability_ratio=0.75,
        information_ratio_vs_buy_hold=0.4,
        benchmark_p_value=0.04,
        src_qtr_changed=False,
    )

    out_path = tmp_path / "summary.json"
    emit_summary(summary, out_path)

    assert out_path.exists()

    with open(out_path) as f:
        loaded = json.load(f)

    assert loaded["experiment_id"] == "exp_2024-01-01T00-00-00Z"
    assert loaded["experiment_name"] == "test_experiment"
    assert loaded["nf_id"] == "NF-20240101-01"
    assert loaded["hypothesis_id"] == "H100"
    assert loaded["verdict"] == "PASS"
    assert loaded["gates_passed"] == 1
    assert loaded["gates_total"] == 1
    assert "data" in loaded
    assert loaded["data"]["tickers"] == ["SPY"]
    assert "selected_params" in loaded
    assert "selection" in loaded
    assert "oos_val_test" in loaded
    assert "benchmark_buy_hold_spy_oos" in loaded
    assert "ablations" in loaded
    assert "gates" in loaded
    assert "perturbation_min_ratio" in loaded
    assert "walk_forward_stability_ratio" in loaded
    assert "information_ratio_vs_buy_hold" in loaded
    assert "benchmark_p_value" in loaded
    assert "src_qtr_changed" in loaded


def test_experiment_summary_reject_verdict(tmp_path):
    """ExperimentSummary supports REJECT verdict with reason."""
    from qtr.tracking.experiment import (
        AblationSummary,
        DataSummary,
        ExperimentSummary,
        GateResult,
        MetricsSummary,
        SelectionSummary,
    )

    data = DataSummary(
        tickers=["SPY"],
        rows=100,
        start="2020-01-01",
        end="2024-01-01",
        train_end="2022-01-01",
        val_end="2023-01-01",
        oos_rows=20,
    )
    selection = SelectionSummary(method="walk_forward_sharpe", folds=4, train_score=0.5)
    oos = MetricsSummary(
        sharpe=0.3,
        profit_factor=1.0,
        max_drawdown=0.2,
        trades=10,
        periods=20,
        total_return=-0.05,
        worst_regime_rolling252_sharpe=-0.5,
    )
    bench = MetricsSummary(
        sharpe=0.8,
        profit_factor=1.2,
        max_drawdown=0.1,
        trades=20,
        periods=20,
        total_return=0.1,
        worst_regime_rolling252_sharpe=0.3,
    )
    ablations = AblationSummary()
    gates = {
        "sharpe_ge_1": GateResult(threshold=1.0, achieved=0.3, passed=False),
        "trades_ge_50": GateResult(threshold=50.0, achieved=10.0, passed=False),
    }
    summary = ExperimentSummary(
        experiment_id="exp_2024-01-01T00-00-00Z",
        experiment_name="failed_experiment",
        nf_id="NF-20240101-02",
        hypothesis_id="H101",
        timestamp_utc="2024-01-01T00:00:00Z",
        runtime_seconds=2.0,
        data=data,
        selected_params={},
        selection=selection,
        oos_val_test=oos,
        benchmark_buy_hold_spy_oos=bench,
        ablations=ablations,
        gates=gates,
        gates_passed=0,
        gates_total=2,
        verdict="REJECT",
        verdict_reason="2/2 gates failed: Sharpe, trades",
        perturbation_min_ratio=0.4,
        walk_forward_stability_ratio=0.3,
        information_ratio_vs_buy_hold=-0.2,
        benchmark_p_value=0.95,
        src_qtr_changed=False,
    )
    assert summary.verdict == "REJECT"
    assert summary.gates_passed == 0
    assert summary.gates_total == 2
    assert "Sharpe" in summary.verdict_reason


def test_emit_summary_creates_parent_directories(tmp_path):
    """emit_summary creates parent directories if they don't exist."""
    from qtr.tracking.experiment import (
        AblationSummary,
        DataSummary,
        ExperimentSummary,
        GateResult,
        MetricsSummary,
        SelectionSummary,
        emit_summary,
    )

    data = DataSummary(
        tickers=["SPY"],
        rows=10,
        start="2020-01-01",
        end="2024-01-01",
        train_end="2022-01-01",
        val_end="2023-01-01",
        oos_rows=2,
    )
    selection = SelectionSummary(method="walk_forward_sharpe", folds=4, train_score=1.0)
    oos = MetricsSummary(
        sharpe=1.0,
        profit_factor=1.3,
        max_drawdown=0.1,
        trades=5,
        periods=2,
        total_return=0.01,
        worst_regime_rolling252_sharpe=0.3,
    )
    bench = MetricsSummary(
        sharpe=0.8,
        profit_factor=1.1,
        max_drawdown=0.1,
        trades=2,
        periods=2,
        total_return=0.01,
        worst_regime_rolling252_sharpe=0.2,
    )
    ablations = AblationSummary()
    gates = {"sharpe_ge_1": GateResult(threshold=1.0, achieved=1.0, passed=True)}
    summary = ExperimentSummary(
        experiment_id="exp_2024-01-01T00-00-00Z",
        experiment_name="test",
        nf_id="NF-20240101-01",
        hypothesis_id="H100",
        timestamp_utc="2024-01-01T00:00:00Z",
        runtime_seconds=1.0,
        data=data,
        selected_params={},
        selection=selection,
        oos_val_test=oos,
        benchmark_buy_hold_spy_oos=bench,
        ablations=ablations,
        gates=gates,
        gates_passed=1,
        gates_total=1,
        verdict="PASS",
        verdict_reason="All gates passed",
        perturbation_min_ratio=0.5,
        walk_forward_stability_ratio=0.7,
        information_ratio_vs_buy_hold=0.3,
        benchmark_p_value=0.05,
        src_qtr_changed=False,
    )

    out_path = tmp_path / "deep" / "nested" / "summary.json"
    emit_summary(summary, out_path)
    assert out_path.exists()
    assert out_path.parent.exists()


def test_log_artifact_non_serializable_metadata_degrades(tmp_path):
    """Non-JSON-serializable sidecar metadata must not crash log_artifact.

    Sidecar metadata may carry numpy scalars/arrays, datetimes, or Paths; the
    writer falls back to ``default=str`` (mirroring ``_save_experiment`` and the
    ``Experiment`` metadata writers) so the value is persisted as its string
    representation rather than aborting the write and losing the artifact record.
    """
    import numpy as np

    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    p = tmp_path / "f.txt"
    p.write_text("hi")
    h = t.log_artifact("a", p, metadata={"arr": np.array([1, 2]), "tag": "x"})
    meta = json.loads((t.log_dir / f"a_{h}.meta.json").read_text())
    assert meta["tag"] == "x"
    assert meta["arr"] == str(np.array([1, 2]))
    t.finish_experiment()


def test_log_artifact_pre_fix_non_serializable_metadata_crashes():
    """Behavioural negative control: bare ``json.dumps`` rejects numpy arrays."""
    import numpy as np

    with pytest.raises(TypeError):
        json.dumps({"arr": np.array([1, 2])})


class TestTrackerConfiguredLogDirectory:
    """``ExperimentTracker`` must honour the configured ``tracking.log_dir``.

    Same nested-vs-flat defect as ``DataCache``: the loader produces
    ``{"tracking": {"log_dir": ...}}`` while the tracker read the literal flat
    key ``"tracking.log_dir"``, so a configured log directory was silently
    ignored and every experiment was written to ``.experiments``.
    """

    @staticmethod
    def _load_config(monkeypatch, tmp_path, payload: str):
        from qtr.utils import config

        monkeypatch.chdir(tmp_path)
        (tmp_path / "config.yaml").write_text(payload)
        config.reset_config()
        return config.load_config()

    def teardown_method(self):
        from qtr.utils import config

        config.reset_config()

    def test_nested_configured_directory_is_used(self, tmp_path, monkeypatch):
        target = tmp_path / "nested-logs"
        self._load_config(monkeypatch, tmp_path, f"tracking:\n  log_dir: {target}\n")
        assert ExperimentTracker().log_dir == target
        assert target.is_dir()

    def test_flat_configured_directory_is_still_used(self, tmp_path, monkeypatch):
        target = tmp_path / "flat-logs"
        self._load_config(monkeypatch, tmp_path, f"tracking.log_dir: {target}\n")
        assert ExperimentTracker().log_dir == target

    def test_absent_setting_keeps_the_default(self, tmp_path, monkeypatch):
        self._load_config(monkeypatch, tmp_path, "{}\n")
        assert ExperimentTracker().log_dir == Path(".experiments")

    def test_the_pre_fix_flat_lookup_ignores_the_nested_setting(self, tmp_path, monkeypatch):
        # Behavioural negative control: the nested value is present and the
        # flat key is not, so the pre-fix expression returned its default.
        target = tmp_path / "nested-logs"
        cfg = self._load_config(monkeypatch, tmp_path, f"tracking:\n  log_dir: {target}\n")
        assert cfg["tracking"]["log_dir"] == str(target)
        assert cfg.get("tracking.log_dir", ".experiments") == ".experiments"


def test_log_dataframe_rejects_path_traversal_name(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    df = pd.DataFrame({"x": [1, 2]})
    with pytest.raises(ValueError, match="escapes the log directory"):
        t.log_dataframe("../evil", df)
    assert not (tmp_path / "logs" / "evil.parquet").exists()
    # clean name still works
    h = t.log_dataframe("good", df)
    assert isinstance(h, str)
    t.finish_experiment()


def test_log_artifact_rejects_path_traversal_name(tmp_path):
    t = ExperimentTracker(log_dir=tmp_path / "logs")
    t.start_experiment("exp")
    src = tmp_path / "src.txt"
    src.write_text("hi")
    with pytest.raises(ValueError, match="escapes the log directory"):
        t.log_artifact("../metaevil", src, metadata={"a": 1})
    assert not any("metaevil" in p.name for p in (tmp_path / "logs").rglob("*") if p.is_file())
    h = t.log_artifact("good", src, metadata={"a": 1})
    assert isinstance(h, str)
    assert (tmp_path / "logs" / f"good_{h}.meta.json").exists()
    t.finish_experiment()
