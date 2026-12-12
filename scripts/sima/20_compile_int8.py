from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from atlasq.sima.common import (
    find_mpk,
    portable_path,
    read_yaml,
    repo_root,
    resolve_path,
    run_logged,
    sha256_file,
    timestamp_slug,
    utc_now,
    validate_sha256,
    write_json,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare or execute a SiMa compile request without guessing compiler commands."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/quantization/faultseg_yolov8n_int8_a.yaml"),
    )
    parser.add_argument("--output", type=Path, help="Compile run directory.")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Run SIMA_COMPILE_CMD. Requires --ack.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Write a mock compile manifest with provenance=mock. No compiler or MPK is produced.",
    )
    parser.add_argument("--ack", action="store_true", help="Acknowledge that the command is user-supplied.")
    parser.add_argument("--timeout", type=int, default=3600)
    return parser.parse_args()


def resolve_config_paths(config_path: Path) -> dict[str, Path | None]:
    config = read_yaml(config_path)
    model = config.get("model") or {}
    if "onnx" not in model:
        raise ValueError(f"{config_path} has no model.onnx")
    onnx = resolve_path(model["onnx"])
    calibration = config.get("calibration") or {}
    tensor = calibration.get("tensor") or {}
    tensor_path = resolve_path(tensor["path"]) if tensor.get("path") else None
    manifest_path = resolve_path(calibration["manifest"]) if calibration.get("manifest") else None
    calibration_dir = resolve_path(config["calibration_path"]) if config.get("calibration_path") else None
    return {
        "onnx": onnx,
        "tensor": tensor_path,
        "manifest": manifest_path,
        "calibration_dir": calibration_dir,
    }


def validate_inputs(config_path: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Path | None]]:
    config = read_yaml(config_path)
    paths = resolve_config_paths(config_path)
    onnx = paths["onnx"]
    if onnx is None or not onnx.is_file():
        raise FileNotFoundError(onnx)
    model = config.get("model") or {}
    onnx_sha = validate_sha256(onnx, model.get("sha256"))

    calibration = config.get("calibration") or {}
    tensor = calibration.get("tensor") or {}
    tensor_path = paths["tensor"]
    tensor_sha = None
    if tensor_path is not None:
        if not tensor_path.is_file():
            raise FileNotFoundError(tensor_path)
        tensor_sha = validate_sha256(tensor_path, tensor.get("sha256"))

    manifest_path = paths["manifest"]
    manifest_sha = None
    if manifest_path is not None:
        if not manifest_path.is_file():
            raise FileNotFoundError(manifest_path)
        manifest_sha = validate_sha256(manifest_path, calibration.get("manifest_sha256"))

    calibration_dir = paths["calibration_dir"]
    if calibration_dir is not None and not calibration_dir.is_dir():
        raise FileNotFoundError(calibration_dir)

    checks = {
        "onnx": portable_path(onnx),
        "onnx_sha256": onnx_sha,
        "onnx_size_bytes": onnx.stat().st_size,
        "tensor": portable_path(tensor_path) if tensor_path else None,
        "tensor_sha256": tensor_sha,
        "manifest": portable_path(manifest_path) if manifest_path else None,
        "manifest_sha256": manifest_sha,
        "calibration_dir": portable_path(calibration_dir) if calibration_dir else None,
        "config_sha256": sha256_file(config_path),
    }
    return config, checks, paths


def main() -> None:
    args = parse_args()
    if args.mock and args.execute:
        raise SystemExit("--mock and --execute are mutually exclusive")
    config_path = resolve_path(args.config)
    if not config_path.is_file():
        raise SystemExit(f"config not found: {config_path}")
    config, checks, paths = validate_inputs(config_path)
    experiment = config.get("experiment") or {}
    name = str(experiment.get("name") or config_path.stem)
    output = (
        args.output.resolve()
        if args.output
        else repo_root() / "artifacts" / "sima" / "compile" / f"{name}_{timestamp_slug()}"
    )
    output.mkdir(parents=True, exist_ok=True)
    shutil.copy2(config_path, output / "request_config.yaml")

    request: dict[str, Any] = {
        "stage": "compile_request",
        "experiment": name,
        "created_at": utc_now(),
        "status": "prepared",
        "provenance": "unavailable",
        "provenance_note": "No compiler has been run.",
        "config": portable_path(config_path),
        "config_sha256": checks["config_sha256"],
        "output": portable_path(output),
        "precision": config.get("precision"),
        "target": config.get("target"),
        "inputs": checks,
        "command": None,
        "exit_code": None,
        "started_at": None,
        "finished_at": None,
        "mpk": [],
        "env_contract": {
            "ATLASQ_CONFIG": "absolute path to the config file",
            "ATLASQ_OUTPUT": "absolute compile output directory",
            "ATLASQ_ONNX": "absolute ONNX path",
            "ATLASQ_TENSOR": "absolute calibration tensor path or empty",
            "ATLASQ_CALIBRATION_DIR": "absolute calibration directory or empty",
            "ATLASQ_IMAGES": "absolute calibration images directory or empty",
            "ATLASQ_MANIFEST": "absolute calibration manifest path or empty",
            "ATLASQ_EXPERIMENT": "experiment name",
            "ATLASQ_PRECISION": "int8 or bf16",
        },
    }
    request_path = output / "compile_request.json"
    write_json(request_path, request)

    print(f"validated config: {config_path}")
    print(f"validated onnx: {checks['onnx']} sha256={checks['onnx_sha256']}")
    if checks["tensor"]:
        print(f"validated calibration tensor: {checks['tensor']} sha256={checks['tensor_sha256']}")
    if checks["manifest"]:
        print(f"validated calibration manifest: {checks['manifest']} sha256={checks['manifest_sha256']}")
    print(f"compile request: {request_path}")

    if args.mock:
        mock_path = output / "mock_compile_manifest.json"
        mock = {
            "stage": "mock_compile",
            "experiment": name,
            "created_at": utc_now(),
            "status": "simulated",
            "provenance": "mock",
            "note": "Mock manifest only. No compiler was run and no MPK was produced.",
            "config": request["config"],
            "config_sha256": request["config_sha256"],
            "inputs": checks,
            "output": request["output"],
            "simulated_mpk": None,
            "simulated_metrics": None,
        }
        write_json(mock_path, mock)
        print(f"mock compile manifest: {mock_path}")
        print("provenance=mock; this is not a Modalix compile result.")
        return

    if not args.execute:
        print("dry-run only. No compiler command is guessed.")
        print("Set SIMA_COMPILE_CMD to the command confirmed by the DevKit audit, then rerun with --execute --ack.")
        print("The command can read the ATLASQ_* environment variables listed in compile_request.json.")
        return

    if not args.ack:
        raise SystemExit("refusing to execute: pass --ack after reviewing the command")
    command = os.environ.get("SIMA_COMPILE_CMD")
    if not command:
        raise SystemExit("SIMA_COMPILE_CMD is not set; refusing to guess a compiler invocation")

    env = os.environ.copy()
    env.update(
        {
            "ATLASQ_CONFIG": str(config_path),
            "ATLASQ_OUTPUT": str(output),
            "ATLASQ_ONNX": str(paths["onnx"]) if paths["onnx"] else "",
            "ATLASQ_TENSOR": str(paths["tensor"]) if paths["tensor"] else "",
            "ATLASQ_CALIBRATION_DIR": str(paths["calibration_dir"]) if paths["calibration_dir"] else "",
            "ATLASQ_IMAGES": str(paths["calibration_dir"] / "images")
            if paths["calibration_dir"]
            else "",
            "ATLASQ_MANIFEST": str(paths["manifest"]) if paths["manifest"] else "",
            "ATLASQ_EXPERIMENT": name,
            "ATLASQ_PRECISION": str(config.get("precision") or ""),
        }
    )
    request.update(command=command, status="running", started_at=utc_now())
    write_json(request_path, request)
    log_path = output / "compile.log"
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
        raise SystemExit(f"compile timed out after {args.timeout}s; see {log_path}") from None

    request.update(exit_code=return_code, finished_at=utc_now())
    mpks = find_mpk(output)
    if return_code != 0 or not mpks:
        request["status"] = "failed"
        request["failure_reason"] = (
            f"compiler exit code {return_code}" if return_code != 0 else "no MPK artifact found"
        )
        write_json(request_path, request)
        raise SystemExit(f"compile failed: {request['failure_reason']}; see {log_path}")

    request["status"] = "succeeded"
    request["mpk"] = [
        {
            "path": portable_path(mpk),
            "sha256": sha256_file(mpk),
            "size_bytes": mpk.stat().st_size,
        }
        for mpk in mpks
    ]
    write_json(request_path, request)
    print(f"compile succeeded; artifacts: {[item['path'] for item in request['mpk']]}")


if __name__ == "__main__":
    main()
