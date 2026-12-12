from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from ultralytics import YOLO

from atlasq.datasets.faultseg import CLASS_NAMES, sha256sum
from atlasq.ml.metrics import summarize_detection_metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate FaultSeg YOLOv8n on the test split.")
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("artifacts/models/faultseg_yolov8n_best.pt"),
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/faultseg/detection/faultseg-detection.yaml"),
    )
    parser.add_argument("--split", default="test")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="0")
    parser.add_argument("--project", type=Path, default=Path("runs/detect"))
    parser.add_argument("--name", default="faultseg_yolov8n_eval")
    parser.add_argument("--output", type=Path, default=Path("artifacts/models"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    weights = args.weights.resolve()
    data = args.data.resolve()
    if not weights.exists():
        raise FileNotFoundError(weights)
    if not data.exists():
        raise FileNotFoundError(data)
    model = YOLO(str(weights))
    metrics = model.val(
        data=str(data),
        split=args.split,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        project=str(args.project.resolve()),
        name=args.name,
        exist_ok=True,
        plots=True,
    )
    payload = {
        "provenance": "measured_desktop",
        "created_at": datetime.now(UTC).isoformat(),
        "split": args.split,
        "classes": list(CLASS_NAMES),
        "weights": str(weights),
        "weights_sha256": sha256sum(weights),
        **summarize_detection_metrics(metrics, CLASS_NAMES),
    }
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    destination = output / "faultseg_yolov8n_metrics.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
