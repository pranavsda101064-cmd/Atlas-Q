from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from atlasq.benchmarks.bundle import (
    BenchmarkBundle,
    canonical_bundle_json,
    result_bundle_sha256,
    validate_bundle,
)
from atlasq.benchmarks.importing import import_result_bundle
from atlasq.benchmarks.stats import summarize_latency, throughput_from_latency
from atlasq.db import Database
from atlasq.db.models import BenchmarkRun, Experiment

MODEL_SHA = "a" * 64
LOG_SHA = "b" * 64


def desktop_bundle(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": "atlasq.result_bundle/v1",
        "run_id": "desktop_test_run",
        "created_at": "2026-12-12T08:00:00+00:00",
        "provenance": "measured_desktop",
        "experiment": "faultseg-int8-a",
        "precision": "int8",
        "device": {
            "name": "Unit-test desktop",
            "kind": "desktop",
            "platform": "Windows",
            "os": "Windows",
            "accelerator": "CPU",
        },
        "runtime": "onnxruntime",
        "runtime_version": "1.20.0",
        "model": {
            "name": "faultseg",
            "format": "onnx",
            "sha256": MODEL_SHA,
            "size_bytes": 12_000_000,
            "opset": 17,
        },
        "input": {"shape": [1, 3, 640, 640], "layout": "NCHW"},
        "config": {"warmup": 1, "iterations": 4, "batch_size": 1},
        "latency": {
            "samples_ms": [10.0, 11.0, 12.0, 13.0],
            "count": 4,
            "min_ms": 10.0,
            "max_ms": 13.0,
            "mean_ms": 11.5,
            "std_ms": 1.29,
            "p50_ms": 11.5,
            "p95_ms": 12.85,
            "p99_ms": 12.97,
        },
        "throughput": {"fps": 86.96, "inferences_per_second": 86.96, "batch_size": 1},
        "power": {"status": "unavailable", "watts": None, "source": None},
        "accuracy": {"status": "not_measured", "metrics": {}},
        "limitations": ["Desktop reference only."],
    }
    payload.update(overrides)
    return payload


def hardware_bundle() -> dict[str, Any]:
    payload = desktop_bundle(
        run_id="modalix_test_run",
        provenance="measured_hardware",
        device={"name": "Modalix DevKit", "kind": "sima", "platform": "Modalix"},
        power={"status": "measured", "watts": 4.2, "source": "Sentinel"},
        attestation={
            "on_device": True,
            "command": "sima-cli benchmark --model faultseg.mpk",
            "log_sha256": LOG_SHA,
            "sdk_version": "1.2.3",
            "runtime_version": "4.5.6",
        },
    )
    return payload


def test_summarize_latency() -> None:
    summary = summarize_latency([1.0, 2.0, 3.0, 4.0])
    assert summary["count"] == 4
    assert summary["p50_ms"] == 2.5
    assert summary["min_ms"] == 1.0
    assert summary["max_ms"] == 4.0


def test_summarize_empty_is_unavailable() -> None:
    summary = summarize_latency([])
    assert summary["count"] == 0
    assert summary["p50_ms"] is None


def test_throughput_from_latency() -> None:
    assert throughput_from_latency(2.0) == 500.0
    assert throughput_from_latency(2.0, batch_size=4) == 2000.0
    assert throughput_from_latency(None) is None
    assert throughput_from_latency(0.0) is None


def test_desktop_bundle_is_valid() -> None:
    bundle = validate_bundle(desktop_bundle())
    assert bundle.provenance.value == "measured_desktop"
    assert len(bundle.latency.samples_ms) == 4


def test_measured_desktop_requires_samples() -> None:
    with pytest.raises(ValidationError, match="latency sample"):
        validate_bundle(desktop_bundle(latency={"samples_ms": [], "count": 0}))


def test_measured_desktop_requires_desktop_device() -> None:
    with pytest.raises(ValidationError, match="device.kind='desktop'"):
        validate_bundle(desktop_bundle(device={"name": "Modalix", "kind": "sima"}))


def test_measured_desktop_requires_model_hash() -> None:
    payload = desktop_bundle()
    payload["model"]["sha256"] = None
    with pytest.raises(ValidationError, match="model SHA256"):
        validate_bundle(payload)


def test_measured_hardware_requires_attestation() -> None:
    payload = hardware_bundle()
    payload["attestation"]["on_device"] = False
    with pytest.raises(ValidationError, match="on_device"):
        validate_bundle(payload)


def test_measured_hardware_requires_command_and_log_hash() -> None:
    payload = hardware_bundle()
    payload["attestation"]["command"] = ""
    with pytest.raises(ValidationError, match="command"):
        validate_bundle(payload)


def test_unavailable_cannot_carry_samples() -> None:
    payload = desktop_bundle(
        provenance="unavailable",
        latency={"samples_ms": [1.0], "count": 1},
        limitations=["No compiler available."],
    )
    with pytest.raises(ValidationError, match="cannot contain latency"):
        validate_bundle(payload)


def test_unavailable_requires_reason() -> None:
    payload = desktop_bundle(
        provenance="unavailable",
        latency={"samples_ms": [], "count": 0},
        limitations=[],
    )
    with pytest.raises(ValidationError, match="state a reason"):
        validate_bundle(payload)


def test_measured_power_only_on_sima() -> None:
    payload = desktop_bundle(power={"status": "measured", "watts": 4.0, "source": "wall"})
    with pytest.raises(ValidationError, match="SiMa device"):
        validate_bundle(payload)


def test_bundle_hash_ignores_embedded_hash() -> None:
    bundle = validate_bundle(desktop_bundle())
    digest = result_bundle_sha256(bundle)
    with_hash = deepcopy(desktop_bundle())
    with_hash["bundle_sha256"] = digest
    assert result_bundle_sha256(validate_bundle(with_hash)) == digest
    assert "bundle_sha256" not in json.loads(canonical_bundle_json(bundle))


def test_import_result_bundle_dedupes(tmp_path: Path) -> None:
    database = Database(f"sqlite:///{tmp_path / 'bench.db'}")
    database.create_all()
    bundle = validate_bundle(desktop_bundle())
    with database.session() as session:
        first, created = import_result_bundle(session, bundle)
        assert created is True
        second, created_again = import_result_bundle(session, bundle)
        assert created_again is False
        assert second.id == first.id
        assert len(session.query(BenchmarkRun).all()) == 1
        assert len(session.query(Experiment).all()) == 1
        assert first.metrics_json["bundle_sha256"] == result_bundle_sha256(bundle)
        assert first.raw_json["bundle_sha256"] == result_bundle_sha256(bundle)


def test_import_does_not_downgrade_experiment(tmp_path: Path) -> None:
    database = Database(f"sqlite:///{tmp_path / 'bench.db'}")
    database.create_all()
    with database.session() as session:
        run, _ = import_result_bundle(session, validate_bundle(hardware_bundle()))
        experiment = session.get(Experiment, run.experiment_id)
        assert experiment is not None
        payload = desktop_bundle(experiment=experiment.name, run_id="desktop_later")
        import_result_bundle(session, validate_bundle(payload))
        refreshed = session.query(Experiment).filter_by(name="faultseg-int8-a").one()
        assert refreshed.provenance == "measured_hardware"
        assert refreshed.config_json["last_run_id"] == "desktop_later"


def test_bundle_schema_rejects_wrong_version() -> None:
    with pytest.raises(ValidationError):
        validate_bundle(desktop_bundle(schema_version="atlasq.result_bundle/v2"))


def test_bundle_model_keeps_unknown_keys() -> None:
    payload = desktop_bundle(custom_field="kept")
    bundle: BenchmarkBundle = validate_bundle(payload)
    assert bundle.model_dump()["custom_field"] == "kept"
