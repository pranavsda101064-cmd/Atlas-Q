from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from atlasq.benchmarks.desktop import (
    load_sample_input,
    measure_preprocess_ms,
    run_desktop_benchmark,
    write_bundle,
)
from atlasq.benchmarks.importing import import_result_bundle
from atlasq.benchmarks.registry import sync_workspace
from atlasq.db import Database
from atlasq.db.models import (
    BenchmarkRun,
    CalibrationSet,
    CompilationRun,
    QuantizationRun,
)


def _calibration_tensor(path: Path, count: int = 4, imgsz: int = 32) -> Path:
    rng = np.random.default_rng(7)
    array = rng.integers(0, 256, size=(count, imgsz, imgsz, 3), dtype=np.uint8)
    np.save(path, array)
    return path


def test_load_sample_input_from_calibration(tmp_path: Path) -> None:
    tensor_path = _calibration_tensor(tmp_path / "cal.npy")
    tensor, source = load_sample_input(calibration_tensor=tensor_path, imgsz=32)
    assert tensor.shape == (1, 3, 32, 32)
    assert tensor.dtype == np.float32
    assert float(tensor.max()) <= 1.0
    assert source["kind"] == "calibration"
    assert source["layout"] == "NHWC"
    assert len(source["sha256"]) == 64


def test_load_sample_input_rejects_wrong_layout(tmp_path: Path) -> None:
    wrong = tmp_path / "wrong.npy"
    np.save(wrong, np.zeros((2, 3, 32, 32), dtype=np.uint8))
    with pytest.raises(ValueError, match="NHWC"):
        load_sample_input(calibration_tensor=wrong, imgsz=32)


def test_load_sample_input_deterministic_random(tmp_path: Path) -> None:
    first, source = load_sample_input(imgsz=16, seed=3)
    second, _ = load_sample_input(imgsz=16, seed=3)
    assert np.array_equal(first, second)
    assert source["kind"] == "deterministic_random"


def test_measure_preprocess_ms() -> None:
    nhwc = np.zeros((1, 16, 16, 3), dtype=np.uint8)
    value = measure_preprocess_ms(nhwc, repeats=3)
    assert value is not None
    assert value >= 0.0


def test_run_desktop_benchmark_with_onnx(tmp_path: Path) -> None:
    onnx = pytest.importorskip("onnx")
    from onnx import TensorProto, helper

    graph = helper.make_graph(
        [helper.make_node("Relu", ["input"], ["output"])],
        "relu_graph",
        [helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, 3, 8, 8])],
        [helper.make_tensor_value_info("output", TensorProto.FLOAT, [1, 3, 8, 8])],
    )
    model = helper.make_model(
        graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=8
    )
    model_path = tmp_path / "tiny.onnx"
    onnx.save(model, model_path)

    bundle = run_desktop_benchmark(
        model_path=model_path,
        runtime="onnxruntime",
        device="cpu",
        calibration_tensor=None,
        warmup=1,
        iterations=3,
        batch_size=1,
        imgsz=8,
        precision="fp32",
        experiment="tiny-relu",
        root=tmp_path,
    )
    payload = bundle.model_dump(mode="json")
    assert payload["provenance"] == "measured_desktop"
    assert payload["device"]["kind"] == "desktop"
    assert payload["latency"]["count"] == 3
    assert len(payload["latency"]["samples_ms"]) == 3
    assert payload["power"]["status"] == "unavailable"
    assert payload["accuracy"]["status"] == "not_measured"
    assert payload["bundle_sha256"]
    assert any("not SiMa" in note for note in payload["limitations"])

    destination = write_bundle(bundle, tmp_path / "results")
    written = json.loads(destination.read_text(encoding="utf-8"))
    assert written["bundle_sha256"] == payload["bundle_sha256"]


def test_run_desktop_benchmark_rejects_mismatched_runtime(tmp_path: Path) -> None:
    model_path = tmp_path / "tiny.pt"
    model_path.write_bytes(b"not-a-model")
    with pytest.raises(ValueError, match="onnxruntime requires"):
        run_desktop_benchmark(
            model_path=model_path,
            runtime="onnxruntime",
            device="cpu",
            calibration_tensor=None,
            warmup=0,
            iterations=1,
            batch_size=1,
            imgsz=8,
            precision="fp32",
            experiment="bad",
            root=tmp_path,
        )


def test_build_bundle_requires_known_runtime(tmp_path: Path) -> None:
    model_path = tmp_path / "tiny.onnx"
    model_path.write_bytes(b"not-a-real-onnx")
    with pytest.raises(ValueError, match="unsupported runtime"):
        run_desktop_benchmark(
            model_path=model_path,
            runtime="tensorrt",
            device="cpu",
            calibration_tensor=None,
            warmup=0,
            iterations=1,
            batch_size=1,
            imgsz=8,
            precision="fp32",
            experiment="bad",
            root=tmp_path,
        )


def _write_workspace(root: Path) -> Path:
    artifacts = root / "artifacts"
    configs = root / "configs" / "quantization"
    (artifacts / "calibration" / "calibration_a").mkdir(parents=True)
    (artifacts / "sima" / "compile" / "dry_run").mkdir(parents=True)
    configs.mkdir(parents=True)
    (artifacts / "calibration" / "calibration_a" / "manifest.json").write_text(
        json.dumps(
            {
                "name": "calibration_a",
                "method": "stratified_random",
                "seed": 42,
                "selection_size": 2,
                "selection_sha256": "c" * 64,
                "class_totals": {"Cracks/Scratches": 1},
                "statistics": {"defect_boxes": 1, "images_with_defects": 1},
                "tensor": {
                    "layout": "NHWC",
                    "shape": [2, 640, 640, 3],
                    "dtype": "uint8",
                    "sha256": "d" * 64,
                },
            }
        ),
        encoding="utf-8",
    )
    configs.joinpath("int8_a.yaml").write_text(
        "experiment:\n  name: faultseg-int8-a\n  status: prepared\n  provenance: unavailable\n"
        "precision: int8\ncalibration:\n  set: calibration_a\n  quantization_method: mse\n"
        "target:\n  platform: SiMa.ai Modalix\n",
        encoding="utf-8",
    )
    (artifacts / "sima" / "compile" / "dry_run" / "compile_request.json").write_text(
        json.dumps({"status": "prepared", "provenance": "unavailable"}), encoding="utf-8"
    )
    return artifacts


def test_sync_workspace_upserts_and_warns(tmp_path: Path) -> None:
    artifacts = _write_workspace(tmp_path)
    results = artifacts / "results"
    results.mkdir(parents=True)
    (results / "broken.json").write_text("{not json", encoding="utf-8")

    database = Database(f"sqlite:///{tmp_path / 'sync.db'}")
    database.create_all()
    with database.session() as session:
        first = sync_workspace(
            session,
            root=tmp_path,
            artifact_root=artifacts,
            config_root=tmp_path / "configs" / "quantization",
        )
        assert first["counts"]["calibration_sets"] == 1
        assert first["counts"]["quantization_runs"] == 1
        assert first["counts"]["compilation_runs"] == 1
        assert first["warnings"], "invalid bundle should be reported, not crash the sync"

        second = sync_workspace(
            session,
            root=tmp_path,
            artifact_root=artifacts,
            config_root=tmp_path / "configs" / "quantization",
        )
        assert session.query(CalibrationSet).count() == 1
        assert session.query(QuantizationRun).count() == 1
        assert session.query(CompilationRun).count() == 1
        assert second["counts"]["benchmark_runs_imported"] == 0


def test_sync_imports_bundles_once(tmp_path: Path) -> None:
    from atlasq.benchmarks.bundle import validate_bundle
    from tests.test_benchmarks import desktop_bundle

    artifacts = _write_workspace(tmp_path)
    results = artifacts / "results"
    results.mkdir(parents=True)
    bundle = validate_bundle(desktop_bundle())
    (results / "desktop.json").write_text(
        json.dumps(bundle.model_dump(mode="json")), encoding="utf-8"
    )

    database = Database(f"sqlite:///{tmp_path / 'sync.db'}")
    database.create_all()
    with database.session() as session:
        report = sync_workspace(
            session,
            root=tmp_path,
            artifact_root=artifacts,
            config_root=tmp_path / "configs" / "quantization",
        )
        assert report["counts"]["benchmark_runs_imported"] == 1
        assert session.query(BenchmarkRun).count() == 1
        again = sync_workspace(
            session,
            root=tmp_path,
            artifact_root=artifacts,
            config_root=tmp_path / "configs" / "quantization",
        )
        assert again["counts"]["benchmark_runs_imported"] == 0
        assert again["counts"]["benchmark_runs_duplicate"] == 1
        assert session.query(BenchmarkRun).count() == 1


def test_import_result_bundle_round_trip(tmp_path: Path) -> None:
    from atlasq.benchmarks.bundle import validate_bundle
    from tests.test_benchmarks import desktop_bundle

    database = Database(f"sqlite:///{tmp_path / 'bench.db'}")
    database.create_all()
    bundle = validate_bundle(desktop_bundle())
    with database.session() as session:
        run, created = import_result_bundle(session, bundle)
        assert created
        assert run.raw_json["schema_version"] == "atlasq.result_bundle/v1"
        assert run.metrics_json["limitations"] == ["Desktop reference only."]
