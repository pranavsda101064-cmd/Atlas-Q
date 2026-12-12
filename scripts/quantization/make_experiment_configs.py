from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

from atlasq.datasets.faultseg import CLASS_NAMES, sha256sum
from atlasq.paths import portable_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Write ATLAS-Q quantization request configs.")
    parser.add_argument("--onnx", type=Path, default=Path("artifacts/models/faultseg_yolov8n.onnx"))
    parser.add_argument(
        "--onnx-manifest",
        type=Path,
        default=Path("artifacts/models/faultseg_yolov8n_onnx_manifest.json"),
    )
    parser.add_argument("--metrics", type=Path, default=Path("artifacts/models/faultseg_yolov8n_metrics.json"))
    parser.add_argument("--calibration", type=Path, default=Path("artifacts/calibration"))
    parser.add_argument("--output", type=Path, default=Path("configs/quantization"))
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def base_config(
    *,
    name: str,
    precision: str,
    onnx: str,
    onnx_manifest: dict[str, Any],
    metrics: dict[str, Any],
    calibration: dict[str, Any] | None,
    calibration_path: str | None,
) -> dict[str, Any]:
    return {
        "experiment": {
            "name": name,
            "status": "prepared",
            "provenance": "unavailable",
            "note": "Configuration only. No SiMa compile or benchmark has been run.",
        },
        "model": {
            "onnx": onnx,
            "sha256": onnx_manifest["onnx_sha256"],
            "size_bytes": onnx_manifest["onnx_size_bytes"],
            "input": {
                "shape": [1, 3, 640, 640],
                "layout": "NCHW",
                "dtype": "float32",
                "color_order": "RGB",
                "normalization": "0..1",
            },
            "output": {"shape": [1, 8, 8400], "layout": "NCHW"},
            "opset": onnx_manifest["opset"],
        },
        "dataset": {
            "name": "faultseg",
            "version": "roboflow-v3-txt",
            "task": "detect",
            "classes": list(CLASS_NAMES),
        },
        "baseline": {
            "runtime": "PyTorch CUDA / ONNX Runtime CPU",
            "provenance": metrics.get("provenance", "measured_desktop"),
            "split": metrics.get("split", "test"),
            "mAP50": metrics["results_dict"].get("metrics/mAP50(B)"),
            "mAP50_95": metrics["results_dict"].get("metrics/mAP50-95(B)"),
        },
        "precision": precision,
        "calibration": calibration,
        "calibration_path": calibration_path,
        "target": {
            "platform": "SiMa.ai Modalix",
            "compiler": "Palette SDK (version to be confirmed by audit)",
            "artifact": "MPK tarball",
        },
    }


def main() -> None:
    args = parse_args()
    onnx = args.onnx.resolve()
    if not onnx.exists():
        raise FileNotFoundError(onnx)
    onnx_label = portable_path(onnx)
    onnx_manifest = load_json(args.onnx_manifest)
    metrics = load_json(args.metrics)
    calibration_root = args.calibration.resolve()
    summary = load_json(calibration_root / "summary.json")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    written: dict[str, Any] = {}
    for key in ("calibration_a", "calibration_b", "calibration_c"):
        manifest_path = calibration_root / key / "manifest.json"
        manifest = load_json(manifest_path)
        tensor = dict(manifest["tensor"] or {})
        if "path" in tensor:
            tensor["path"] = portable_path(Path(tensor["path"]))
        calibration = {
            "set": key,
            "method": manifest["method"],
            "manifest": portable_path(manifest_path),
            "manifest_sha256": sha256sum(manifest_path),
            "image_list": manifest["image_list"],
            "image_count": manifest["selection_size"],
            "selection_sha256": manifest["selection_sha256"],
            "tensor": tensor,
            "layout": "NHWC",
            "quantization_method": "mse",
            "notes": (
                "ATLAS-Q request manifest. Field names may need translation to the "
                "installed Palette compiler schema after the SiMa audit."
            ),
        }
        config = base_config(
            name=f"faultseg_yolov8n_int8_{key[-1]}",
            precision="int8",
            onnx=onnx_label,
            onnx_manifest=onnx_manifest,
            metrics=metrics,
            calibration=calibration,
            calibration_path=portable_path(calibration_root / key),
        )
        destination = output / f"faultseg_yolov8n_int8_{key[-1]}.yaml"
        destination.write_text(
            yaml.safe_dump(config, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        written[destination.name] = sha256sum(destination)
        summary["sets"][key]["quantization_config"] = portable_path(destination)

    bf16 = base_config(
        name="faultseg_yolov8n_bf16_preview",
        precision="bf16",
        onnx=onnx_label,
        onnx_manifest=onnx_manifest,
        metrics=metrics,
        calibration=None,
        calibration_path=None,
    )
    bf16["experiment"]["note"] = (
        "BF16 preview configuration only. Confirm compiler support after the SiMa audit."
    )
    destination = output / "faultseg_yolov8n_bf16_preview.yaml"
    destination.write_text(yaml.safe_dump(bf16, sort_keys=False, allow_unicode=True), encoding="utf-8")
    written[destination.name] = sha256sum(destination)

    summary["configs"] = written
    summary["onnx_sha256"] = onnx_manifest["onnx_sha256"]
    summary_path = output / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(written, indent=2))


if __name__ == "__main__":
    main()
