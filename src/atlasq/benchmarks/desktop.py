"""Repeatable desktop benchmark harness for ONNX Runtime and PyTorch.

The harness measures model-only inference latency on the development
workstation. Results are always labeled ``measured_desktop``; they are never
Modalix evidence. Power is reported as unavailable because laptop software
telemetry cannot measure board or wall power.
"""

from __future__ import annotations

import platform
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from atlasq.benchmarks.bundle import (
    BenchmarkBundle,
    result_bundle_sha256,
    sha256_file,
    validate_bundle,
)
from atlasq.benchmarks.stats import summarize_latency, throughput_from_latency
from atlasq.provenance import Provenance

DEFAULT_IMGSZ = 640


@dataclass
class InferenceMeasurement:
    samples_ms: list[float]
    runtime: str
    runtime_version: str
    provider: str
    device: str
    output_shape: list[int]
    extra: dict[str, Any]


def _git_commit(root: Path) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    value = completed.stdout.strip()
    return value if completed.returncode == 0 and value else None


def _cuda_name() -> str | None:
    try:
        import torch  # noqa: PLC0415
    except ImportError:
        return None
    if not torch.cuda.is_available():
        return None
    return torch.cuda.get_device_name(torch.cuda.current_device())


def environment_snapshot(root: Path, *, runtime: str | None = None) -> dict[str, Any]:
    import psutil  # noqa: PLC0415

    payload: dict[str, Any] = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count_logical": psutil.cpu_count(logical=True),
        "cpu_count_physical": psutil.cpu_count(logical=False),
        "memory_total_bytes": psutil.virtual_memory().total,
        "git_commit": _git_commit(root),
        "cuda_device": _cuda_name(),
    }
    try:
        import onnxruntime  # noqa: PLC0415

        payload["onnxruntime"] = onnxruntime.__version__
        payload["onnxruntime_providers"] = list(onnxruntime.get_available_providers())
    except ImportError:
        payload["onnxruntime"] = None
    try:
        import torch  # noqa: PLC0415

        payload["torch"] = torch.__version__
        payload["torch_cuda"] = torch.version.cuda
    except ImportError:
        payload["torch"] = None
    if runtime:
        payload["runtime"] = runtime
    return payload


def resolve_onnx_provider(device: str) -> str:
    import onnxruntime  # noqa: PLC0415

    available = onnxruntime.get_available_providers()
    if device in {"auto", "cuda"} and "CUDAExecutionProvider" in available:
        return "CUDAExecutionProvider"
    if device in {"auto", "cpu"}:
        return "CPUExecutionProvider"
    raise ValueError(
        f"device {device!r} is not available for ONNX Runtime; providers={available}"
    )


def load_sample_input(
    *,
    calibration_tensor: Path | None = None,
    imgsz: int = DEFAULT_IMGSZ,
    batch_size: int = 1,
    seed: int = 42,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Return an NCHW float32 RGB tensor in 0..1 and describe its source."""
    if calibration_tensor is not None:
        path = calibration_tensor.resolve()
        if not path.exists():
            raise FileNotFoundError(f"calibration tensor not found: {path}")
        array = np.load(path, mmap_mode="r")
        if array.ndim != 4 or array.shape[1:] != (imgsz, imgsz, 3):
            raise ValueError(
                f"expected NHWC calibration tensor (N, {imgsz}, {imgsz}, 3), got {array.shape}"
            )
        if array.shape[0] < batch_size:
            raise ValueError(
                f"calibration tensor has {array.shape[0]} images, batch requires {batch_size}"
            )
        nhwc = np.array(array[:batch_size], dtype=np.uint8, copy=True)
        source = {
            "kind": "calibration",
            "path": path.as_posix(),
            "sha256": sha256_file(path),
            "layout": "NHWC",
            "dtype": "uint8",
            "index": 0,
            "batch_size": batch_size,
        }
    else:
        rng = np.random.default_rng(seed)
        nhwc = rng.integers(0, 256, size=(batch_size, imgsz, imgsz, 3), dtype=np.uint8)
        source = {
            "kind": "deterministic_random",
            "seed": seed,
            "layout": "NHWC",
            "dtype": "uint8",
            "batch_size": batch_size,
        }

    nchw = np.ascontiguousarray(nhwc.transpose(0, 3, 1, 2), dtype=np.float32) / 255.0
    return nchw, source


def measure_preprocess_ms(nhwc: np.ndarray, repeats: int = 25) -> float | None:
    if repeats <= 0:
        return None
    samples: list[float] = []
    for _ in range(repeats):
        start = time.perf_counter()
        np.ascontiguousarray(nhwc.transpose(0, 3, 1, 2), dtype=np.float32) / 255.0
        samples.append((time.perf_counter() - start) * 1000.0)
    return float(np.percentile(samples, 50))


def benchmark_onnx(
    model_path: Path,
    tensor: np.ndarray,
    *,
    device: str = "cpu",
    warmup: int = 10,
    iterations: int = 100,
    threads: int = 1,
) -> InferenceMeasurement:
    import onnxruntime as ort  # noqa: PLC0415

    provider = resolve_onnx_provider(device)
    options = ort.SessionOptions()
    options.intra_op_num_threads = max(1, threads)
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model_path), sess_options=options, providers=[provider])
    input_meta = session.get_inputs()[0]
    output_meta = session.get_outputs()[0]
    feed = {input_meta.name: tensor}

    for _ in range(max(0, warmup)):
        session.run(None, feed)

    samples: list[float] = []
    output_shape: list[int] = []
    for _ in range(max(1, iterations)):
        start = time.perf_counter()
        outputs = session.run(None, feed)
        samples.append((time.perf_counter() - start) * 1000.0)
        if not output_shape:
            output_shape = [int(dim) for dim in outputs[0].shape]

    return InferenceMeasurement(
        samples_ms=samples,
        runtime="onnxruntime",
        runtime_version=ort.__version__,
        provider=provider,
        device=device,
        output_shape=output_shape,
        extra={
            "input_name": input_meta.name,
            "input_shape": [int(dim) for dim in input_meta.shape if isinstance(dim, int)],
            "input_type": input_meta.type,
            "output_name": output_meta.name,
            "output_type": output_meta.type,
        },
    )


def benchmark_pytorch(
    model_path: Path,
    tensor: np.ndarray,
    *,
    device: str = "cpu",
    warmup: int = 10,
    iterations: int = 100,
) -> InferenceMeasurement:
    import torch  # noqa: PLC0415
    from ultralytics import YOLO  # noqa: PLC0415

    if device.startswith("cuda") and not torch.cuda.is_available():
        raise ValueError("CUDA requested but torch.cuda.is_available() is false")
    torch_device = torch.device(device)
    wrapper = YOLO(str(model_path), task="detect")
    network = wrapper.model.to(torch_device).eval()
    inputs = torch.from_numpy(tensor).to(torch_device)

    output_shape: list[int] = []
    with torch.inference_mode():
        for _ in range(max(0, warmup)):
            network(inputs)
        if torch_device.type == "cuda":
            torch.cuda.synchronize()
        samples: list[float] = []
        for _ in range(max(1, iterations)):
            start = time.perf_counter()
            outputs = network(inputs)
            if torch_device.type == "cuda":
                torch.cuda.synchronize()
            samples.append((time.perf_counter() - start) * 1000.0)
            if not output_shape:
                first = outputs[0] if isinstance(outputs, (list, tuple)) else outputs
                output_shape = [int(dim) for dim in first.shape]

    return InferenceMeasurement(
        samples_ms=samples,
        runtime="pytorch",
        runtime_version=torch.__version__,
        provider="cuda" if torch_device.type == "cuda" else "cpu",
        device=str(torch_device),
        output_shape=output_shape,
        extra={
            "cuda_version": torch.version.cuda,
            "cuda_device": _cuda_name(),
            "torch_threads": torch.get_num_threads(),
        },
    )


def _memory_snapshot(device: str, runtime: str) -> dict[str, Any]:
    import psutil  # noqa: PLC0415

    process = psutil.Process()
    payload: dict[str, Any] = {
        "process_rss_bytes": int(process.memory_info().rss),
    }
    if device.startswith("cuda"):
        try:
            import torch  # noqa: PLC0415

            if torch.cuda.is_available():
                payload["device_memory_bytes"] = int(torch.cuda.max_memory_allocated())
                payload["device_memory_reserved_bytes"] = int(torch.cuda.max_memory_reserved())
        except ImportError:
            pass
    payload["runtime"] = runtime
    return payload


def build_bundle(
    *,
    model_path: Path,
    measurement: InferenceMeasurement,
    input_source: dict[str, Any],
    input_tensor: np.ndarray,
    warmup: int,
    iterations: int,
    batch_size: int,
    precision: str,
    experiment: str,
    calibration_tensor: Path | None,
    preprocess_ms: float | None,
    root: Path,
    notes: list[str] | None = None,
) -> BenchmarkBundle:
    stats = summarize_latency(measurement.samples_ms)
    p50 = stats["p50_ms"]
    assert p50 is None or isinstance(p50, float)
    fps = throughput_from_latency(p50, batch_size)
    created_at = datetime.now(UTC)
    run_id = (
        f"desktop_{measurement.runtime}_{measurement.provider.lower()}_"
        f"{created_at.strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    )
    input_shape = [int(dim) for dim in input_tensor.shape]
    payload = {
        "schema_version": "atlasq.result_bundle/v1",
        "run_id": run_id,
        "created_at": created_at.isoformat(),
        "provenance": Provenance.MEASURED_DESKTOP.value,
        "experiment": experiment,
        "precision": precision,
        "device": {
            "name": f"{platform.node() or 'desktop'} / {measurement.extra.get('cuda_device') or 'CPU'}",
            "kind": "desktop",
            "platform": platform.platform(),
            "os": platform.system(),
            "accelerator": measurement.extra.get("cuda_device") or "CPU",
        },
        "runtime": measurement.runtime,
        "runtime_version": measurement.runtime_version,
        "model": {
            "name": model_path.stem,
            "path": model_path.as_posix(),
            "format": model_path.suffix.lstrip("."),
            "sha256": sha256_file(model_path),
            "size_bytes": model_path.stat().st_size,
            "opset": 17 if model_path.suffix.lower() == ".onnx" else None,
        },
        "input": {
            "shape": input_shape,
            "layout": "NCHW",
            "dtype": "float32",
            "color_order": "RGB",
            "normalization": "0..1",
            "source": input_source,
        },
        "config": {
            "warmup": warmup,
            "iterations": iterations,
            "batch_size": batch_size,
            "threads": 1,
            "provider": measurement.provider,
            "measurement": "model_only",
        },
        "latency": {**stats, "samples_ms": measurement.samples_ms},
        "throughput": {
            "fps": fps,
            "inferences_per_second": fps,
            "batch_size": batch_size,
        },
        "stages_ms": {
            "preprocess_p50_ms": preprocess_ms,
            "inference_p50_ms": p50,
        },
        "memory": _memory_snapshot(measurement.device, measurement.runtime),
        "power": {
            "status": "unavailable",
            "watts": None,
            "source": None,
            "note": "Desktop software telemetry cannot measure Modalix or wall power.",
        },
        "accuracy": {
            "status": "not_measured",
            "metrics": {},
            "source": None,
            "note": "Accuracy is tracked separately from the latency harness.",
        },
        "environment": environment_snapshot(root, runtime=measurement.runtime),
        "attestation": {
            "on_device": False,
            "collected_by": "atlasq desktop benchmark harness",
            "command": " ".join(sys.argv),
            "sdk_version": None,
            "runtime_version": measurement.runtime_version,
        },
        "limitations": [
            "Desktop reference only; this is not SiMa Modalix hardware evidence.",
            "Model-only latency excludes image decode, output handling, and deployment overhead.",
            "Laptop thermal state and background load can affect the measurements.",
            "Power and energy are unavailable from desktop software telemetry.",
        ],
        "notes": notes or [],
        "calibration_tensor": (
            calibration_tensor.as_posix() if calibration_tensor is not None else None
        ),
        "extra": measurement.extra,
    }
    bundle = validate_bundle(payload)
    bundle_payload = bundle.model_dump(mode="json")
    bundle_payload["bundle_sha256"] = result_bundle_sha256(bundle)
    return validate_bundle(bundle_payload)


def write_bundle(bundle: BenchmarkBundle, output_dir: Path) -> Path:
    import json  # noqa: PLC0415

    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{bundle.run_id}.json"
    destination.write_text(
        json.dumps(bundle.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8"
    )
    return destination


def run_desktop_benchmark(
    *,
    model_path: Path,
    runtime: str,
    device: str,
    calibration_tensor: Path | None,
    warmup: int,
    iterations: int,
    batch_size: int,
    imgsz: int,
    precision: str,
    experiment: str,
    root: Path,
    threads: int = 1,
) -> BenchmarkBundle:
    model_path = model_path.resolve()
    if not model_path.exists():
        raise FileNotFoundError(model_path)
    if model_path.suffix.lower() not in {".onnx", ".pt"}:
        raise ValueError(f"unsupported model format: {model_path.suffix}")

    tensor, source = load_sample_input(
        calibration_tensor=calibration_tensor,
        imgsz=imgsz,
        batch_size=batch_size,
    )
    nhwc = np.ascontiguousarray(tensor.transpose(0, 2, 3, 1))
    preprocess_ms = measure_preprocess_ms(nhwc)

    if runtime == "onnxruntime":
        if model_path.suffix.lower() != ".onnx":
            raise ValueError("onnxruntime requires an .onnx model")
        measurement = benchmark_onnx(
            model_path,
            tensor,
            device=device,
            warmup=warmup,
            iterations=iterations,
            threads=threads,
        )
    elif runtime == "pytorch":
        if model_path.suffix.lower() != ".pt":
            raise ValueError("pytorch requires a .pt checkpoint")
        resolved_device = device
        if device == "auto":
            try:
                import torch  # noqa: PLC0415

                resolved_device = "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                resolved_device = "cpu"
        measurement = benchmark_pytorch(
            model_path,
            tensor,
            device=resolved_device,
            warmup=warmup,
            iterations=iterations,
        )
    else:
        raise ValueError(f"unsupported runtime: {runtime}")

    return build_bundle(
        model_path=model_path,
        measurement=measurement,
        input_source=source,
        input_tensor=tensor,
        warmup=warmup,
        iterations=iterations,
        batch_size=batch_size,
        precision=precision,
        experiment=experiment,
        calibration_tensor=calibration_tensor,
        preprocess_ms=preprocess_ms,
        root=root,
    )
