from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from ultralytics import YOLO

from atlasq.datasets.faultseg import sha256sum


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export a trained FaultSeg YOLO model to ONNX.")
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("artifacts/models/faultseg_yolov8n_best.pt"),
    )
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--opset", type=int, default=17)
    parser.add_argument("--output", type=Path, default=Path("artifacts/models"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    weights = args.weights.resolve()
    if not weights.exists():
        raise FileNotFoundError(weights)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(weights))
    exported = Path(
        model.export(
            format="onnx",
            imgsz=args.imgsz,
            opset=args.opset,
            simplify=False,
            dynamic=False,
            half=False,
        )
    )
    destination = output / "faultseg_yolov8n.onnx"
    if exported.resolve() != destination.resolve():
        destination.write_bytes(exported.read_bytes())
    manifest = {
        "stage": "export",
        "provenance": "measured_desktop",
        "created_at": datetime.now(UTC).isoformat(),
        "source_weights": str(weights),
        "source_weights_sha256": sha256sum(weights),
        "onnx": str(destination),
        "onnx_sha256": sha256sum(destination),
        "onnx_size_bytes": destination.stat().st_size,
        "imgsz": args.imgsz,
        "opset": args.opset,
        "dynamic": False,
        "simplify": False,
        "half": False,
    }
    manifest_path = output / "faultseg_yolov8n_onnx_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
