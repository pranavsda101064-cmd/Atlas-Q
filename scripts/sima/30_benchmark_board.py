from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path
from typing import Any

from atlasq.sima.common import (
    find_mpk,
    portable_path,
    read_json,
    repo_root,
    resolve_path,
    run_logged,
    sha256_file,
    timestamp_slug,
    utc_now,
    write_json,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a user-supplied SiMa benchmark command and record the evidence."
    )
    parser.add_argument("--mpk", type=Path, help="MPK file or directory. Defaults to the latest compile output.")
    parser.add_argument("--name", default="faultseg_yolov8n")
    parser.add_argument("--output", type=Path, help="Benchmark run directory.")
    parser.add_argument("--metrics", type=Path, help="Optional metrics JSON produced by the benchmark.")
    parser.add_argument(
        "--calibration-dir",
        type=Path,
        default=Path("artifacts/calibration/calibration_a"),
    )
    parser.add_argument("--execute", action="store_true", help="Run SIMA_BENCHMARK_CMD. Requires --ack.")
    parser.add_argument("--ack", action="store_true", help="Acknowledge that the command is user-supplied.")
    parser.add_argument(
        "--confirm-hardware",
        action="store_true",
        help="Assert that the command ran on Modalix hardware. Without this, provenance stays unavailable.",
    )
    parser.add_argument("--timeout", type=int, default=3600)
    return parser.parse_args()


def resolve_mpk(explicit: Path | None) -> Path:
    if explicit is not None:
        path = resolve_path(explicit)
        candidates = find_mpk(path) if path.is_dir() else [path]
    else:
        root = repo_root() / "artifacts" / "sima" / "compile"
        candidates = find_mpk(root) if root.is_dir() else []
    candidates = [path for path in candidates if path.is_file()]
    if not candidates:
        raise SystemExit("no MPK artifact found; run the compile wrapper first or pass --mpk")
    return max(candidates, key=lambda path: path.stat().st_mtime)


def main() -> None:
    args = parse_args()
    mpk = resolve_mpk(args.mpk)
    output = (
        args.output.resolve()
        if args.output
        else repo_root() / "artifacts" / "sima" / "benchmark" / f"{args.name}_{timestamp_slug()}"
    )
    output.mkdir(parents=True, exist_ok=True)
    calibration_dir = resolve_path(args.calibration_dir)
    request: dict[str, Any] = {
        "stage": "benchmark_request",
        "name": args.name,
        "created_at": utc_now(),
        "status": "prepared",
        "provenance": "unavailable",
        "provenance_note": "No benchmark has been run.",
        "mpk": {
            "path": portable_path(mpk),
            "sha256": sha256_file(mpk),
            "size_bytes": mpk.stat().st_size,
        },
        "output": portable_path(output),
        "calibration_dir": portable_path(calibration_dir) if calibration_dir.is_dir() else None,
        "command": None,
        "exit_code": None,
        "started_at": None,
        "finished_at": None,
        "metrics": None,
        "metrics_source": None,
        "env_contract": {
            "ATLASQ_MPK": "absolute MPK path",
            "ATLASQ_OUTPUT": "absolute benchmark output directory",
            "ATLASQ_CALIBRATION_DIR": "absolute calibration directory or empty",
            "ATLASQ_IMAGES": "absolute calibration images directory or empty",
            "ATLASQ_NAME": "benchmark name",
        },
    }
    request_path = output / "benchmark_request.json"
    write_json(request_path, request)
    print(f"mpk: {request['mpk']['path']} sha256={request['mpk']['sha256']}")
    print(f"benchmark request: {request_path}")

    if not args.execute:
        print("dry-run only. No benchmark command is guessed.")
        print("Set SIMA_BENCHMARK_CMD to the verified on-device command, then rerun with --execute --ack.")
        print("Add --confirm-hardware only when the command really ran on Modalix.")
        return

    if not args.ack:
        raise SystemExit("refusing to execute: pass --ack after reviewing the command")
    command = os.environ.get("SIMA_BENCHMARK_CMD")
    if not command:
        raise SystemExit("SIMA_BENCHMARK_CMD is not set; refusing to guess a benchmark invocation")

    env = os.environ.copy()
    env.update(
        {
            "ATLASQ_MPK": str(mpk),
            "ATLASQ_OUTPUT": str(output),
            "ATLASQ_CALIBRATION_DIR": str(calibration_dir) if calibration_dir.is_dir() else "",
            "ATLASQ_IMAGES": str(calibration_dir / "images") if calibration_dir.is_dir() else "",
            "ATLASQ_NAME": args.name,
        }
    )
    request.update(command=command, status="running", started_at=utc_now())
    write_json(request_path, request)
    log_path = output / "benchmark.log"
    try:
        return_code = run_logged(
            command,
            cwd=repo_root(),
            log_path=log_path,
            env=env,
            timeout=args.timeout,
        )
    except subprocess.TimeoutExpired:
        request.update(status="failed", exit_code=124, finished_at=utc_now())
        write_json(request_path, request)
        raise SystemExit(f"benchmark timed out after {args.timeout}s; see {log_path}") from None

    metrics = None
    metrics_source = None
    if args.metrics is not None:
        metrics_path = resolve_path(args.metrics)
        if not metrics_path.is_file():
            raise SystemExit(f"metrics file not found: {metrics_path}")
        metrics = read_json(metrics_path)
        metrics_source = {
            "path": portable_path(metrics_path),
            "sha256": sha256_file(metrics_path),
        }

    confirmed = args.confirm_hardware and return_code == 0
    record = {
        **request,
        "status": "succeeded" if return_code == 0 else "failed",
        "exit_code": return_code,
        "finished_at": utc_now(),
        "log": portable_path(log_path),
        "metrics": metrics,
        "metrics_source": metrics_source,
        "provenance": "measured_hardware" if confirmed else "unavailable",
        "provenance_note": (
            "User confirmed an on-device Modalix benchmark."
            if confirmed
            else "Command exit status alone is not treated as measured hardware evidence."
        ),
        "note": "ATLAS-Q does not parse or invent benchmark metrics; metrics are user-supplied.",
    }
    record_path = output / "benchmark_record.json"
    write_json(record_path, record)
    print(f"benchmark record: {record_path}")
    if return_code != 0:
        raise SystemExit(f"benchmark command failed with exit code {return_code}; see {log_path}")


if __name__ == "__main__":
    main()
