from __future__ import annotations

import argparse
import csv
import json
import platform
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

import torch
import ultralytics
from ultralytics import YOLO

from atlasq.datasets.faultseg import CLASS_NAMES, sha256sum
from atlasq.ml.metrics import summarize_detection_metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train YOLOv8n on prepared FaultSeg detection data.")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/faultseg/detection/faultseg-detection.yaml"),
    )
    parser.add_argument("--weights", default="yolov8n.pt")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="0")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--patience", type=int, default=15)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project", type=Path, default=Path("runs/detect"))
    parser.add_argument("--name", default="faultseg_yolov8n")
    parser.add_argument("--artifact-dir", type=Path, default=Path("artifacts/models"))
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def read_history(csv_path: Path) -> list[dict[str, str]]:
    if not csv_path.exists():
        return []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    args = parse_args()
    data_path = args.data.resolve()
    if not data_path.exists():
        raise FileNotFoundError(data_path)
    artifact_dir = args.artifact_dir.resolve()
    artifact_dir.mkdir(parents=True, exist_ok=True)
    project_dir = args.project.resolve()
    started_at = datetime.now(UTC).isoformat()

    model = YOLO(args.weights)
    train_result = model.train(
        data=str(data_path),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=args.workers,
        patience=args.patience,
        seed=args.seed,
        deterministic=True,
        project=str(project_dir),
        name=args.name,
        exist_ok=True,
        resume=args.resume,
        pretrained=True,
        plots=True,
        val=True,
        cache=False,
    )
    save_dir = Path(train_result.save_dir)
    best = save_dir / "weights" / "best.pt"
    if not best.exists():
        raise FileNotFoundError(f"training did not produce {best}")

    test_metrics = model.val(
        data=str(data_path),
        split="test",
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        project=str(project_dir),
        name=f"{args.name}_test",
        exist_ok=True,
        plots=True,
    )
    metrics_payload = {
        "provenance": "measured_desktop",
        "split": "test",
        "classes": list(CLASS_NAMES),
        **summarize_detection_metrics(test_metrics, CLASS_NAMES),
    }
    metrics_path = artifact_dir / "faultseg_yolov8n_metrics.json"
    metrics_path.write_text(json.dumps(metrics_payload, indent=2) + "\n", encoding="utf-8")

    best_artifact = artifact_dir / "faultseg_yolov8n_best.pt"
    shutil.copy2(best, best_artifact)
    history = read_history(save_dir / "results.csv")
    manifest = {
        "stage": "training",
        "provenance": "measured_desktop",
        "started_at": started_at,
        "finished_at": datetime.now(UTC).isoformat(),
        "data": str(data_path),
        "data_sha256": sha256sum(data_path),
        "weights": args.weights,
        "best_pt": str(best_artifact),
        "best_pt_sha256": sha256sum(best_artifact),
        "best_pt_size_bytes": best_artifact.stat().st_size,
        "save_dir": str(save_dir),
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "device": args.device,
        "seed": args.seed,
        "history": history,
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "torch": torch.__version__,
            "torch_cuda": torch.version.cuda,
            "cuda_available": torch.cuda.is_available(),
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "ultralytics": ultralytics.__version__,
        },
        "test_metrics": metrics_payload,
    }
    manifest_path = artifact_dir / "faultseg_yolov8n_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"metrics": str(metrics_path), "manifest": str(manifest_path)}, indent=2))


if __name__ == "__main__":
    main()
