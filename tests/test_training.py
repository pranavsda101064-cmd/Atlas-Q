from __future__ import annotations

import json
from pathlib import Path

import pytest

from atlasq.training import (
    best_epoch,
    index_training,
    read_args_yaml,
    read_results_csv,
    summarize_metrics,
)

CSV_HEADER = (
    "epoch,time,train/box_loss,train/cls_loss,train/dfl_loss,"
    "metrics/precision(B),metrics/recall(B),metrics/mAP50(B),metrics/mAP50-95(B),"
    "val/box_loss,val/cls_loss,val/dfl_loss\n"
)


def write_run(root: Path, name: str = "run_a") -> Path:
    run_dir = root / name
    (run_dir / "weights").mkdir(parents=True)
    (run_dir / "results.csv").write_text(
        CSV_HEADER + "1,60.0,0.9,0.5,1.1,0.5,0.4,0.3,0.2,0.8,0.4,1.0\n"
        "2,120.0,0.7,0.4,0.9,0.8,0.7,0.65,0.55,0.7,0.3,0.9\n",
        encoding="utf-8",
    )
    (run_dir / "args.yaml").write_text(
        "model: yolov8n.pt\nbatch: 16\nimgsz: 640\nseed: 42\nepochs: 50\n"
        'device: "0"\noptimizer: auto\ndata: /repo/data/faultseg/detection.yaml\n',
        encoding="utf-8",
    )
    (run_dir / "weights" / "best.pt").write_bytes(b"weights")
    (run_dir / "results.png").write_bytes(b"png")
    return run_dir


def test_read_results_csv_maps_columns(tmp_path: Path):
    run_dir = write_run(tmp_path)
    epochs = read_results_csv(run_dir / "results.csv")
    assert len(epochs) == 2
    assert epochs[0]["epoch"] == 1.0
    assert epochs[0]["map50_95"] == 0.2
    assert epochs[1]["recall"] == 0.7
    # Unmapped learning-rate groups must not leak into the epoch records.
    assert "lr/pg0" not in epochs[0]


def test_read_results_csv_missing_file(tmp_path: Path):
    assert read_results_csv(tmp_path / "nope.csv") == []


def test_best_epoch_picks_highest_map(tmp_path: Path):
    epochs = read_results_csv(write_run(tmp_path) / "results.csv")
    best = best_epoch(epochs)
    assert best is not None
    assert best["epoch"] == 2.0
    assert best_epoch([]) is None
    assert best_epoch([{"epoch": 1.0, "map50_95": None}]) is None


def test_read_args_yaml_flattens(tmp_path: Path):
    args = read_args_yaml(write_run(tmp_path) / "args.yaml")
    assert args["imgsz"] == "640"
    assert args["device"] == "0"
    assert read_args_yaml(tmp_path / "missing.yaml") == {}


def test_summarize_metrics_reports_absent_classes(tmp_path: Path):
    payload = {
        "created_at": "2026-01-01T00:00:00+00:00",
        "split": "test",
        "provenance": "measured_desktop",
        "weights_sha256": "a" * 64,
        "results_dict": {"metrics/mAP50-95(B)": 0.5},
        "per_class": {
            "Wheel": {"precision": 0.9, "recall": 1.0, "ap50": 1.0, "ap50_95": 0.9},
            "Discoloration": {
                "precision": None,
                "recall": None,
                "ap50": None,
                "ap50_95": None,
            },
        },
        "present_classes": ["Wheel"],
        "confusion_matrix": [[1.0, 0.0], [0.0, 2.0]],
        "speed_ms": {"inference": 12.0},
    }
    path = tmp_path / "run_metrics.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    summary = summarize_metrics(path)
    assert summary is not None
    assert summary["present_classes"] == ["Wheel"]
    assert set(summary["absent_classes"]) == {"Cracks-Scratches", "Discoloration", "Shelling"}
    assert len(summary["sha256"]) == 64


def test_summarize_metrics_handles_broken_json(tmp_path: Path):
    path = tmp_path / "bad_metrics.json"
    path.write_text("{not json", encoding="utf-8")
    assert summarize_metrics(path) is None
    assert summarize_metrics(tmp_path / "missing.json") is None


def test_index_training_finds_runs_and_metrics(tmp_path: Path):
    run_root = tmp_path / "runs"
    write_run(run_root)
    # Eval folders also carry results.csv; they must not be double counted as new runs.
    (run_root / "run_a_eval").mkdir()
    metrics_dir = tmp_path / "artifacts" / "models"
    metrics_dir.mkdir(parents=True)
    (metrics_dir / "faultseg_yolov8n_metrics.json").write_text(
        json.dumps({"results_dict": {"metrics/mAP50-95(B)": 0.6}, "present_classes": ["Wheel"]}),
        encoding="utf-8",
    )

    payload = index_training(run_root, metrics_dir)
    assert payload["provenance"] == "measured_desktop"
    assert [run["name"] for run in payload["runs"]] == ["run_a"]
    run = payload["runs"][0]
    assert run["epochs_completed"] == 2
    assert run["train_seconds"] == 120.0
    assert run["best_epoch"]["map50_95"] == 0.55
    assert len(run["weights"]["sha256"]) == 64
    assert run["plots"][0] == {"name": "results.png", "path": (run_root / "run_a" / "results.png").as_posix(), "exists": True}
    assert len(payload["evaluations"]) == 1


def test_index_training_handles_missing_dirs(tmp_path: Path):
    payload = index_training(tmp_path / "none", tmp_path / "also_none")
    assert payload["runs"] == []
    assert payload["evaluations"] == []


@pytest.mark.parametrize("bad", ["", "   "])
def test_read_results_csv_ignores_blank_input(tmp_path: Path, bad: str):
    path = tmp_path / "blank.csv"
    path.write_text(bad, encoding="utf-8")
    assert read_results_csv(path) == []
