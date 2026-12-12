from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from ultralytics import YOLO

from atlasq.datasets.faultseg import CLASS_NAMES, sha256sum
from atlasq.ml.metrics import summarize_detection_metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate exported FaultSeg ONNX on the test split.")
    parser.add_argument(
        "--onnx",
        type=Path,
        default=Path("artifacts/models/faultseg_yolov8n.onnx"),
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/faultseg/detection/faultseg-detection.yaml"),
    )
    parser.add_argument("--split", default="test")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--project", type=Path, default=Path("runs/detect"))
    parser.add_argument("--name", default="faultseg_yolov8n_onnx_eval")
    parser.add_argument("--output", type=Path, default=Path("artifacts/models"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    onnx_path = args.onnx.resolve()
    data = args.data.resolve()
    if not onnx_path.exists():
        raise FileNotFoundError(onnx_path)
    if not data.exists():
        raise FileNotFoundError(data)
    model = YOLO(str(onnx_path), task="detect")
    metrics = model.val(
        data=str(data),
        split=args.split,
        imgsz=args.imgsz,
        device="cpu",
        project=str(args.project.resolve()),
        name=args.name,
        exist_ok=True,
        plots=True,
    )
    payload = {
        "provenance": "measured_desktop",
        "created_at": datetime.now(UTC).isoformat(),
        "split": args.split,
        "runtime": "onnxruntime-cpu",
        "classes": list(CLASS_NAMES),
        "onnx": str(onnx_path),
        "onnx_sha256": sha256sum(onnx_path),
        **summarize_detection_metrics(metrics, CLASS_NAMES),
    }
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    destination = output / "faultseg_yolov8n_onnx_metrics.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
