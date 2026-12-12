from __future__ import annotations

import argparse
import json
from pathlib import Path

from atlasq.benchmarks.desktop import run_desktop_benchmark, write_bundle
from atlasq.benchmarks.importing import import_result_bundle
from atlasq.config import Settings
from atlasq.db import Database
from atlasq.paths import repo_root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a repeatable desktop model-only benchmark and write a result bundle."
    )
    parser.add_argument(
        "--model",
        type=Path,
        default=Path("artifacts/models/faultseg_yolov8n.onnx"),
    )
    parser.add_argument(
        "--runtime",
        choices=["onnxruntime", "pytorch"],
        default="onnxruntime",
    )
    parser.add_argument("--device", default="cpu", help="cpu, cuda, or auto")
    parser.add_argument(
        "--calibration",
        type=Path,
        default=Path("artifacts/calibration/calibration_a/calibration_a_nhwc.uint8.npy"),
        help="Optional NHWC uint8 calibration tensor; deterministic random input is used if missing.",
    )
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--precision", default="fp32")
    parser.add_argument("--experiment", default="faultseg_yolov8n_fp32_desktop")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/results/desktop"),
    )
    parser.add_argument(
        "--register",
        action="store_true",
        help="Import the new bundle into the local experiment database.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = repo_root()
    calibration = args.calibration if args.calibration.exists() else None
    if args.calibration.exists() is False and args.calibration.name:
        print(f"warning: calibration tensor not found, using deterministic input: {args.calibration}")

    bundle = run_desktop_benchmark(
        model_path=args.model,
        runtime=args.runtime,
        device=args.device,
        calibration_tensor=calibration,
        warmup=args.warmup,
        iterations=args.iterations,
        batch_size=args.batch,
        imgsz=args.imgsz,
        precision=args.precision,
        experiment=args.experiment,
        root=root,
    )
    destination = write_bundle(bundle, args.output)
    print(
        json.dumps(
            {
                "bundle": destination.as_posix(),
                "run_id": bundle.run_id,
                "provenance": bundle.provenance.value,
                "device": bundle.device.name,
                "runtime": f"{bundle.runtime} {bundle.runtime_version}",
                "p50_ms": bundle.latency.p50_ms,
                "p95_ms": bundle.latency.p95_ms,
                "p99_ms": bundle.latency.p99_ms,
                "fps": bundle.throughput.fps,
                "power": bundle.power.status,
            },
            indent=2,
        )
    )

    if args.register:
        settings = Settings()
        database = Database(settings.database_url)
        database.create_all()
        with database.session() as session:
            run, created = import_result_bundle(session, bundle, source_path=destination)
        print(f"registered: {run.id} (created={created})")


if __name__ == "__main__":
    main()
