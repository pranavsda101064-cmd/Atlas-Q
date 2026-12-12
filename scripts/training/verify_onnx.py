from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from ultralytics import YOLO

from atlasq.datasets.faultseg import sha256sum


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify PyTorch/ONNX parity for FaultSeg YOLOv8n.")
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("artifacts/models/faultseg_yolov8n_best.pt"),
    )
    parser.add_argument(
        "--onnx",
        type=Path,
        default=Path("artifacts/models/faultseg_yolov8n.onnx"),
    )
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--atol", type=float, default=1e-3)
    parser.add_argument("--output", type=Path, default=Path("artifacts/models"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    weights = args.weights.resolve()
    onnx_path = args.onnx.resolve()
    if not weights.exists():
        raise FileNotFoundError(weights)
    if not onnx_path.exists():
        raise FileNotFoundError(onnx_path)

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    sample = torch.rand(1, 3, args.imgsz, args.imgsz, dtype=torch.float32)

    model = YOLO(str(weights)).model.eval()
    with torch.no_grad():
        torch_output = model(sample)
    if isinstance(torch_output, (tuple, list)):
        torch_output = torch_output[0]
    torch_array = torch_output.detach().cpu().numpy()

    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    onnx_array = session.run(None, {input_name: sample.numpy()})[0]
    if onnx_array.ndim == 2:
        onnx_array = np.expand_dims(onnx_array, axis=0)
    if torch_array.ndim == 2:
        torch_array = np.expand_dims(torch_array, axis=0)
    if torch_array.shape != onnx_array.shape:
        raise ValueError(f"shape mismatch: torch={torch_array.shape} onnx={onnx_array.shape}")
    difference = np.abs(torch_array - onnx_array)
    payload = {
        "stage": "onnx_parity",
        "provenance": "measured_desktop",
        "created_at": datetime.now(UTC).isoformat(),
        "weights": str(weights),
        "weights_sha256": sha256sum(weights),
        "onnx": str(onnx_path),
        "onnx_sha256": sha256sum(onnx_path),
        "input_shape": list(sample.shape),
        "output_shape": list(torch_array.shape),
        "max_abs_diff": float(difference.max()),
        "mean_abs_diff": float(difference.mean()),
        "atol": args.atol,
        "passed": bool(difference.max() <= args.atol),
        "providers": session.get_providers(),
    }
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "faultseg_yolov8n_onnx_parity.json"
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    if not payload["passed"]:
        raise SystemExit("ONNX parity check failed")


if __name__ == "__main__":
    main()
