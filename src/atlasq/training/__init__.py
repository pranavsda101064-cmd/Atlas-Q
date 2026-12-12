"""Read-only indexing of Ultralytics training runs and evaluation metrics.

This module never trains, mutates, or fabricates anything. It reports only files that
already exist on disk, together with their hashes and the provenance implied by their
contents (a locally trained checkpoint is ``measured_desktop``).
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from atlasq.datasets.faultseg import CLASS_NAMES

TRAINING_PROVENANCE = "measured_desktop"
PLOT_FILES = (
    "results.png",
    "confusion_matrix.png",
    "confusion_matrix_normalized.png",
    "BoxPR_curve.png",
    "BoxF1_curve.png",
    "BoxP_curve.png",
    "BoxR_curve.png",
    "labels.jpg",
)
# Columns of Ultralytics results.csv mapped onto stable API keys.
EPOCH_COLUMNS = {
    "epoch": "epoch",
    "time": "time_s",
    "train/box_loss": "train_box_loss",
    "train/cls_loss": "train_cls_loss",
    "train/dfl_loss": "train_dfl_loss",
    "metrics/precision(B)": "precision",
    "metrics/recall(B)": "recall",
    "metrics/mAP50(B)": "map50",
    "metrics/mAP50-95(B)": "map50_95",
    "val/box_loss": "val_box_loss",
    "val/cls_loss": "val_cls_loss",
    "val/dfl_loss": "val_dfl_loss",
}


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def read_results_csv(path: Path) -> list[dict[str, float | None]]:
    """Parse results.csv into a list of epoch records with stable keys."""
    if not path.is_file():
        return []
    epochs: list[dict[str, float | None]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            normalised = {key.strip(): value for key, value in row.items() if key is not None}
            record: dict[str, float | None] = {}
            for column, key in EPOCH_COLUMNS.items():
                value = _to_float(normalised.get(column))
                if value is not None or column == "epoch":
                    record[key] = value
            if record:
                epochs.append(record)
    return epochs


def read_args_yaml(path: Path) -> dict[str, str]:
    """Read the flat ``key: value`` lines from an Ultralytics args.yaml."""
    if not path.is_file():
        return {}
    args: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith((" ", "#", "-")) or ":" not in line:
            continue
        key, _, value = line.partition(":")
        args[key.strip()] = value.strip().strip('"').strip("'")
    return args


def best_epoch(epochs: list[dict[str, float | None]]) -> dict[str, float | None] | None:
    scored = [epoch for epoch in epochs if epoch.get("map50_95") is not None]
    if not scored:
        return None
    return max(scored, key=lambda epoch: epoch["map50_95"] or 0.0)


def summarize_metrics(path: Path, class_names: tuple[str, ...] = CLASS_NAMES) -> dict[str, Any] | None:
    """Load a metrics JSON produced by ``scripts/training/evaluate*.py``."""
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    per_class = payload.get("per_class") or {}
    present = payload.get("present_classes") or [
        name for name, scores in per_class.items() if scores.get("ap50") is not None
    ]
    return {
        "path": path.as_posix(),
        "sha256": sha256_file(path),
        "created_at": payload.get("created_at"),
        "split": payload.get("split"),
        "provenance": payload.get("provenance"),
        "weights": payload.get("weights"),
        "weights_sha256": payload.get("weights_sha256"),
        "results": payload.get("results_dict") or {},
        "per_class": per_class,
        "present_classes": present,
        "absent_classes": [name for name in class_names if name not in present],
        "confusion_matrix": payload.get("confusion_matrix") or [],
        "speed_ms": payload.get("speed_ms") or {},
        "fitness": payload.get("fitness"),
    }


def _iso(mtime: float) -> str:
    return datetime.fromtimestamp(mtime, tz=UTC).isoformat()


def index_run(run_dir: Path, root: Path) -> dict[str, Any]:
    """Describe one Ultralytics run directory."""
    weights = run_dir / "weights" / "best.pt"
    epochs = read_results_csv(run_dir / "results.csv")
    best = best_epoch(epochs)
    args = read_args_yaml(run_dir / "args.yaml")
    plots = [
        {"name": name, "path": (run_dir / name).as_posix(), "exists": (run_dir / name).is_file()}
        for name in PLOT_FILES
    ]
    return {
        "name": run_dir.name,
        "path": run_dir.as_posix(),
        "root": root.as_posix(),
        "dataset": args.get("data"),
        "base_model": args.get("model"),
        "epochs_configured": int(args["epochs"]) if args.get("epochs", "").isdigit() else None,
        "batch": int(args["batch"]) if args.get("batch", "").isdigit() else None,
        "imgsz": int(args["imgsz"]) if args.get("imgsz", "").isdigit() else None,
        "seed": int(args["seed"]) if args.get("seed", "").lstrip("-").isdigit() else None,
        "device": args.get("device"),
        "optimizer": args.get("optimizer"),
        "created_at": _iso(run_dir.stat().st_mtime),
        "epochs_completed": len(epochs),
        "train_seconds": epochs[-1].get("time_s") if epochs else None,
        "epochs": epochs,
        "best_epoch": best,
        "weights": (
            {
                "path": weights.as_posix(),
                "sha256": sha256_file(weights),
                "size_bytes": weights.stat().st_size,
            }
            if weights.is_file()
            else None
        ),
        "plots": plots,
        "provenance": TRAINING_PROVENANCE,
        "note": (
            "Locally trained checkpoint. Training on a laptop CPU is desktop reference "
            "evidence and says nothing about Modalix."
        ),
    }


def evaluation_directories(artifact_root: Path) -> list[Path]:
    """Where evaluate.py output may live, most specific first."""
    return [Path.cwd() / "artifacts" / "models", artifact_root / "models"]


def index_cross_validation(directory: Path) -> list[dict[str, Any]]:
    """Load cross-validation reports written by scripts/training/cross_validate.py.

    Each report covers the *training* split only; the authors' valid and test
    partitions are never read. ``group`` records whether folds held out whole source
    frames (``frame``) or individual images (``image``, which leaks augmentation
    siblings and overstates accuracy).
    """
    if not directory.is_dir():
        return []
    reports: list[dict[str, Any]] = []
    for path in sorted(directory.glob("faultseg_yolov8n_crossval*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        aggregates = payload.get("aggregates") or {}
        if not aggregates:
            continue
        reports.append(
            {
                "path": path.as_posix(),
                "created_at": payload.get("created_at"),
                "provenance": payload.get("provenance"),
                "group": payload.get("group", "image"),
                "folds": payload.get("folds"),
                "seed": payload.get("seed"),
                "imgsz": payload.get("imgsz"),
                "batch": payload.get("batch"),
                "evaluated_split": payload.get("evaluated_split"),
                "weights_sha256": payload.get("weights_sha256"),
                "aggregates": aggregates,
                "per_class_aggregates": payload.get("per_class_aggregates") or {},
                "leakage": payload.get("leakage") or {},
                "fold_records": payload.get("fold_records") or [],
            }
        )
    # Frame-disjoint first: it is the defensible number and leads the UI.
    reports.sort(key=lambda report: (report["group"] != "frame", report["group"]))
    return reports


def index_training(
    run_root: Path,
    metrics_dir: Path,
    class_names: tuple[str, ...] = CLASS_NAMES,
    extra_metrics_dirs: tuple[Path, ...] = (),
) -> dict[str, Any]:
    """Index every Ultralytics run directory plus any evaluation metrics files."""
    run_root = run_root.resolve()
    metrics_dir = metrics_dir.resolve()
    runs: list[dict[str, Any]] = []
    if run_root.is_dir():
        for run_dir in sorted(run_root.iterdir()):
            if not run_dir.is_dir():
                continue
            if not (run_dir / "args.yaml").is_file() and not (run_dir / "results.csv").is_file():
                continue
            runs.append(index_run(run_dir, run_root))
    runs.sort(key=lambda run: run["created_at"], reverse=True)

    evaluations: list[dict[str, Any]] = []
    seen: set[Path] = set()
    for directory in (metrics_dir, *extra_metrics_dirs):
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*_metrics.json")):
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            summary = summarize_metrics(resolved, class_names)
            if summary is not None:
                evaluations.append(summary)

    return {
        "run_root": run_root.as_posix(),
        "metrics_dir": metrics_dir.as_posix(),
        "provenance": TRAINING_PROVENANCE,
        "classes": list(class_names),
        "runs": runs,
        "evaluations": evaluations,
        "cross_validation": index_cross_validation(metrics_dir),
        "notes": [
            "Training ran on this laptop, so this is measured_desktop reference evidence.",
            "No Modalix training or on-device accuracy exists.",
        ],
    }
