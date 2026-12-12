"""Synchronize commit-able workspace artifacts into the experiment database.

The repository is the source of truth for handoff evidence. This module reads
the manifests, configs, and result bundles that are committed (or generated
locally) and upserts their metadata for the API and dashboard. It never invents
a compile, MPK, or hardware result.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from atlasq.benchmarks.bundle import load_bundle, sha256_file
from atlasq.benchmarks.importing import import_result_bundle
from atlasq.db.models import (
    CalibrationSet,
    CompilationRun,
    Dataset,
    ModelArtifact,
    QuantizationRun,
)
from atlasq.paths import portable_path, repo_root


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return payload


def _read_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected a YAML mapping in {path}")
    return payload


def _upsert_dataset(session: Session, dataset_root: Path, root: Path) -> Dataset | None:
    manifest_path = dataset_root / "manifest.json"
    if not manifest_path.exists():
        return None
    manifest = _read_json(manifest_path)
    name = str(manifest.get("name") or "faultseg")
    version = str(manifest.get("version") or "v1")
    dataset = session.scalar(
        select(Dataset).where(Dataset.name == name, Dataset.version == version)
    )
    if dataset is None:
        dataset = Dataset(name=name, version=version)
        session.add(dataset)
    dataset.source_uri = str(manifest.get("source") or manifest.get("doi") or "")
    dataset.license = manifest.get("license")
    dataset.sha256 = manifest.get("yaml_sha256")
    dataset.image_count = int(manifest.get("total_images") or 0)
    dataset.classes = list(manifest.get("classes") or [])
    dataset.class_count = len(dataset.classes)
    dataset.manifest = manifest
    session.flush()
    return dataset


def _upsert_models(
    session: Session, artifact_root: Path, root: Path, classes: list[str]
) -> dict[str, ModelArtifact]:
    models: dict[str, ModelArtifact] = {}
    models_dir = artifact_root / "models"
    training_path = models_dir / "faultseg_yolov8n_manifest.json"
    onnx_path = models_dir / "faultseg_yolov8n_onnx_manifest.json"
    parity_path = models_dir / "faultseg_yolov8n_onnx_parity.json"
    inspection_path = artifact_root / "sima" / "faultseg_yolov8n_onnx_inspection.json"

    training = _read_json(training_path) if training_path.exists() else {}
    weights_path = models_dir / "faultseg_yolov8n_best.pt"
    if weights_path.exists():
        name = "faultseg-yolov8n-pt"
        model = session.scalar(select(ModelArtifact).where(ModelArtifact.name == name))
        if model is None:
            model = ModelArtifact(name=name)
            session.add(model)
        model.framework = "pytorch"
        model.format = "pt"
        model.path = portable_path(weights_path, root)
        model.sha256 = training.get("best_pt_sha256") or sha256_file(weights_path)
        model.size_bytes = weights_path.stat().st_size
        model.classes = classes
        model.metadata_json = {
            "stage": training.get("stage", "training"),
            "provenance": training.get("provenance", "measured_desktop"),
            "started_at": training.get("started_at"),
            "finished_at": training.get("finished_at"),
            "epochs": training.get("epochs"),
            "imgsz": training.get("imgsz"),
            "batch": training.get("batch"),
            "seed": training.get("seed"),
            "device": training.get("device"),
            "data_sha256": training.get("data_sha256"),
        }
        models["pt"] = model

    onnx_manifest = _read_json(onnx_path) if onnx_path.exists() else {}
    onnx_model_path = models_dir / "faultseg_yolov8n.onnx"
    if onnx_model_path.exists():
        name = "faultseg-yolov8n-onnx"
        model = session.scalar(select(ModelArtifact).where(ModelArtifact.name == name))
        if model is None:
            model = ModelArtifact(name=name)
            session.add(model)
        parity = _read_json(parity_path) if parity_path.exists() else {}
        inspection = _read_json(inspection_path) if inspection_path.exists() else {}
        model.framework = "onnx"
        model.format = "onnx"
        model.path = portable_path(onnx_model_path, root)
        model.sha256 = onnx_manifest.get("onnx_sha256") or sha256_file(onnx_model_path)
        model.size_bytes = onnx_model_path.stat().st_size
        model.classes = classes
        model.metadata_json = {
            "stage": onnx_manifest.get("stage", "export"),
            "provenance": onnx_manifest.get("provenance", "measured_desktop"),
            "opset": onnx_manifest.get("opset"),
            "dynamic": onnx_manifest.get("dynamic"),
            "simplify": onnx_manifest.get("simplify"),
            "parity": parity,
            "inspection": {
                "ir_version": inspection.get("ir_version"),
                "opsets": inspection.get("opsets"),
                "node_count": inspection.get("node_count"),
                "initializer_count": inspection.get("initializer_count"),
                "op_counts": inspection.get("op_counts"),
                "watched_ops": inspection.get("watched_ops"),
            },
        }
        models["onnx"] = model

    session.flush()
    return models


def _upsert_calibration(session: Session, artifact_root: Path, root: Path) -> int:
    count = 0
    for manifest_path in sorted((artifact_root / "calibration").glob("*/manifest.json")):
        manifest = _read_json(manifest_path)
        name = str(manifest.get("name") or manifest_path.parent.name)
        calibration = session.scalar(
            select(CalibrationSet).where(CalibrationSet.name == name)
        )
        if calibration is None:
            calibration = CalibrationSet(name=name)
            session.add(calibration)
        tensor = manifest.get("tensor") or {}
        statistics = manifest.get("statistics") or {}
        calibration.method = str(manifest.get("method") or "")
        calibration.seed = int(manifest.get("seed") or 42)
        calibration.image_count = int(
            manifest.get("selection_size") or len(manifest.get("images") or [])
        )
        calibration.defect_boxes = int(statistics.get("defect_boxes") or 0)
        calibration.images_with_defects = int(statistics.get("images_with_defects") or 0)
        calibration.layout = str(tensor.get("layout") or "NHWC")
        calibration.tensor_shape = list(tensor.get("shape") or [])
        calibration.tensor_dtype = str(tensor.get("dtype") or "uint8")
        calibration.selection_sha256 = manifest.get("selection_sha256")
        calibration.tensor_sha256 = tensor.get("sha256")
        calibration.manifest_path = portable_path(manifest_path, root)
        calibration.manifest_json = {
            "source_root": manifest.get("source_root"),
            "dataset_size": manifest.get("dataset_size"),
            "class_totals": manifest.get("class_totals"),
            "statistics": statistics,
            "image_list": manifest.get("image_list"),
            "tensor": tensor,
        }
        count += 1
    session.flush()
    return count


def _upsert_quantization(
    session: Session, config_root: Path, root: Path, models: dict[str, ModelArtifact]
) -> int:
    count = 0
    for config_path in sorted(config_root.glob("*.yaml")):
        config = _read_yaml(config_path)
        experiment = config.get("experiment") or {}
        name = str(experiment.get("name") or config_path.stem)
        precision = str(config.get("precision") or ("bf16" if "bf16" in name else "int8"))
        calibration = config.get("calibration") or {}
        target = config.get("target") or {}
        record = session.scalar(select(QuantizationRun).where(QuantizationRun.name == name))
        if record is None:
            record = QuantizationRun(name=name)
            session.add(record)
        record.precision = precision
        record.calibration_set = calibration.get("set")
        record.method = calibration.get("quantization_method")
        record.status = str(experiment.get("status") or "prepared")
        record.provenance = str(experiment.get("provenance") or "unavailable")
        record.target = str(target.get("platform") or "SiMa.ai Modalix")
        record.config_path = portable_path(config_path, root)
        record.config_sha256 = sha256_file(config_path)
        record.config_json = config
        count += 1
    session.flush()
    return count


def _upsert_compilation(session: Session, artifact_root: Path, root: Path) -> int:
    count = 0
    compile_root = artifact_root / "sima" / "compile"
    if not compile_root.exists():
        return 0
    for directory in sorted(path for path in compile_root.iterdir() if path.is_dir()):
        request_path = directory / "compile_request.json"
        mock_path = directory / "mock_compile_manifest.json"
        compile_manifest_path = directory / "compile_manifest.json"

        if mock_path.exists():
            payload = _read_json(mock_path)
            name = f"mock:{directory.name}"
            record = session.scalar(
                select(CompilationRun).where(CompilationRun.name == name)
            )
            if record is None:
                record = CompilationRun(name=name)
                session.add(record)
            record.status = str(payload.get("status") or "simulated")
            record.provenance = str(payload.get("provenance") or "mock")
            record.config_path = str(payload.get("config") or "")
            record.mpk_path = payload.get("simulated_mpk")
            record.mpk_sha256 = None
            record.command = None
            record.log_path = None
            record.request_json = payload
            record.target = "SiMa.ai Modalix"
            count += 1
            continue

        if compile_manifest_path.exists():
            payload = _read_json(compile_manifest_path)
            name = f"compile:{directory.name}"
            record = session.scalar(
                select(CompilationRun).where(CompilationRun.name == name)
            )
            if record is None:
                record = CompilationRun(name=name)
                session.add(record)
            record.status = str(payload.get("status") or "succeeded")
            record.provenance = str(payload.get("provenance") or "measured_hardware")
            record.config_path = str(payload.get("config") or "")
            record.mpk_path = payload.get("mpk") or payload.get("mpk_path")
            record.mpk_sha256 = payload.get("mpk_sha256")
            record.command = payload.get("command")
            record.log_path = payload.get("log") or payload.get("log_path")
            record.request_json = payload
            count += 1
            continue

        if request_path.exists():
            payload = _read_json(request_path)
            name = f"request:{directory.name}"
            record = session.scalar(
                select(CompilationRun).where(CompilationRun.name == name)
            )
            if record is None:
                record = CompilationRun(name=name)
                session.add(record)
            record.status = str(payload.get("status") or "prepared")
            record.provenance = str(payload.get("provenance") or "unavailable")
            record.config_path = str(payload.get("config") or "")
            record.mpk_path = None
            record.mpk_sha256 = None
            record.command = payload.get("command")
            record.log_path = None
            record.request_json = payload
            target = payload.get("target") or {}
            record.target = str(target.get("platform") or "SiMa.ai Modalix")
            count += 1
    session.flush()
    return count


def _import_result_bundles(
    session: Session, artifact_root: Path, root: Path, warnings: list[str]
) -> tuple[int, int]:
    imported = 0
    duplicates = 0
    results_root = artifact_root / "results"
    if not results_root.exists():
        return imported, duplicates
    for path in sorted(results_root.rglob("*.json")):
        try:
            bundle = load_bundle(path)
        except Exception as exc:  # noqa: BLE001 - keep syncing other bundles
            warnings.append(f"{portable_path(path, root)}: {type(exc).__name__}: {exc}")
            continue
        try:
            source = path.resolve().relative_to(root.resolve())
        except ValueError:
            source = path.resolve()
        _run, created = import_result_bundle(session, bundle, source_path=source)
        if created:
            imported += 1
        else:
            duplicates += 1
    return imported, duplicates


def sync_workspace(
    session: Session,
    *,
    root: Path | None = None,
    artifact_root: Path | None = None,
    config_root: Path | None = None,
) -> dict[str, Any]:
    """Upsert workspace evidence into the database and return a sync report."""
    workspace = (root or repo_root()).resolve()
    artifacts = (artifact_root or workspace / "artifacts").resolve()
    configs = (config_root or workspace / "configs" / "quantization").resolve()
    warnings: list[str] = []
    counts: dict[str, int] = {}

    dataset = _upsert_dataset(session, workspace / "data" / "faultseg" / "detection", workspace)
    classes = list(dataset.classes) if dataset is not None else []
    counts["datasets"] = 1 if dataset is not None else 0

    models = _upsert_models(session, artifacts, workspace, classes)
    counts["models"] = len(models)
    counts["calibration_sets"] = _upsert_calibration(session, artifacts, workspace)
    counts["quantization_runs"] = _upsert_quantization(session, configs, workspace, models)
    counts["compilation_runs"] = _upsert_compilation(session, artifacts, workspace)
    imported, duplicates = _import_result_bundles(session, artifacts, workspace, warnings)
    counts["benchmark_runs_imported"] = imported
    counts["benchmark_runs_duplicate"] = duplicates

    session.commit()
    return {
        "workspace": workspace.as_posix(),
        "artifact_root": artifacts.as_posix(),
        "config_root": configs.as_posix(),
        "counts": counts,
        "warnings": warnings,
    }
