"""Versioned result-bundle schema and provenance enforcement.

A bundle is the only supported way to import a benchmark result. The rules here
are intentionally strict: a bundle cannot claim ``measured_hardware`` without
on-device attestation, and an unavailable/unsupported result cannot carry fake
latency numbers.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from atlasq.provenance import Provenance

SCHEMA_VERSION = "atlasq.result_bundle/v1"
SHA256_PATTERN = r"^[a-fA-F0-9]{64}$"
_HEX64 = re.compile(SHA256_PATTERN)


class BundleDevice(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str = Field(min_length=1, max_length=240)
    kind: Literal["desktop", "sima", "simulator", "mock", "unknown"] = "unknown"
    platform: str = ""
    os: str = ""
    accelerator: str = ""
    memory_bytes: int | None = Field(default=None, ge=0)


class BundleModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str = Field(min_length=1, max_length=240)
    path: str = ""
    format: str = "onnx"
    sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)
    size_bytes: int | None = Field(default=None, ge=0)
    opset: int | None = Field(default=None, ge=0)


class BundleAttestation(BaseModel):
    """Evidence that a bundle really came from the device it claims."""

    model_config = ConfigDict(extra="allow")

    on_device: bool = False
    collected_by: str = ""
    command: str = ""
    log_path: str = ""
    log_sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)
    sdk_version: str | None = None
    compiler_version: str | None = None
    runtime_version: str | None = None
    driver_version: str | None = None
    device_serial: str | None = None


class BundleLatency(BaseModel):
    model_config = ConfigDict(extra="allow")

    samples_ms: list[float] = Field(default_factory=list)
    count: int = Field(default=0, ge=0)
    min_ms: float | None = None
    max_ms: float | None = None
    mean_ms: float | None = None
    std_ms: float | None = None
    p50_ms: float | None = None
    p95_ms: float | None = None
    p99_ms: float | None = None

    @field_validator("samples_ms")
    @classmethod
    def _finite_samples(cls, value: list[float]) -> list[float]:
        for sample in value:
            if sample != sample or sample in (float("inf"), float("-inf")):
                raise ValueError("latency samples must be finite")
            if sample < 0:
                raise ValueError("latency samples must be non-negative")
        return value


class BundleThroughput(BaseModel):
    model_config = ConfigDict(extra="allow")

    fps: float | None = Field(default=None, ge=0)
    inferences_per_second: float | None = Field(default=None, ge=0)
    batch_size: int = Field(default=1, ge=1)


class BundlePower(BaseModel):
    model_config = ConfigDict(extra="allow")

    status: Literal["measured", "unavailable", "unsupported"] = "unavailable"
    watts: float | None = Field(default=None, ge=0)
    source: str | None = None
    energy_j_per_inference: float | None = Field(default=None, ge=0)
    note: str | None = None


class BundleAccuracy(BaseModel):
    model_config = ConfigDict(extra="allow")

    status: Literal["not_measured", "reference", "measured"] = "not_measured"
    metrics: dict[str, Any] = Field(default_factory=dict)
    source: str | None = None
    note: str | None = None


class BenchmarkBundle(BaseModel):
    """A single importable benchmark result."""

    model_config = ConfigDict(extra="allow")

    schema_version: Literal["atlasq.result_bundle/v1"] = SCHEMA_VERSION
    run_id: str = Field(min_length=1, max_length=120)
    created_at: datetime
    provenance: Provenance
    experiment: str = Field(default="default", min_length=1, max_length=200)
    precision: str = Field(default="fp32", min_length=1, max_length=40)
    device: BundleDevice
    runtime: str = Field(min_length=1, max_length=120)
    runtime_version: str = ""
    model: BundleModel
    input: dict[str, Any] = Field(default_factory=dict)
    config: dict[str, Any] = Field(default_factory=dict)
    latency: BundleLatency = Field(default_factory=BundleLatency)
    throughput: BundleThroughput = Field(default_factory=BundleThroughput)
    memory: dict[str, Any] = Field(default_factory=dict)
    power: BundlePower = Field(default_factory=BundlePower)
    accuracy: BundleAccuracy = Field(default_factory=BundleAccuracy)
    environment: dict[str, Any] = Field(default_factory=dict)
    attestation: BundleAttestation = Field(default_factory=BundleAttestation)
    limitations: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _enforce_provenance(self) -> BenchmarkBundle:
        provenance = self.provenance
        measured = provenance in {Provenance.MEASURED_DESKTOP, Provenance.MEASURED_HARDWARE}

        if self.latency.samples_ms and self.latency.count != len(self.latency.samples_ms):
            raise ValueError("latency.count must equal the number of latency samples")

        if measured and self.latency.count <= 0:
            raise ValueError("measured provenance requires at least one latency sample")

        if measured and not self.latency.samples_ms:
            raise ValueError("measured provenance requires the raw latency samples")

        if provenance is Provenance.MEASURED_DESKTOP:
            if self.device.kind != "desktop":
                raise ValueError("measured_desktop requires device.kind='desktop'")
            if self.device.name.strip().lower() in {"", "unknown"}:
                raise ValueError("measured_desktop requires a named device")

        if provenance is Provenance.MEASURED_HARDWARE:
            if self.device.kind != "sima":
                raise ValueError("measured_hardware requires device.kind='sima'")
            if not self.attestation.on_device:
                raise ValueError("measured_hardware requires attestation.on_device=true")
            if not self.attestation.command.strip():
                raise ValueError("measured_hardware requires the exact on-device command")
            if not self.attestation.log_sha256 or not _HEX64.fullmatch(
                self.attestation.log_sha256
            ):
                raise ValueError("measured_hardware requires attestation.log_sha256")
            if not self.attestation.sdk_version:
                raise ValueError("measured_hardware requires attestation.sdk_version")
            if not self.attestation.runtime_version:
                raise ValueError("measured_hardware requires attestation.runtime_version")
            if self.device.name.strip().lower() in {"", "unknown"}:
                raise ValueError("measured_hardware requires a named Modalix device")

        if provenance is Provenance.SIMULATED and self.device.kind != "simulator":
            raise ValueError("simulated results require device.kind='simulator'")

        if provenance is Provenance.MOCK and self.device.kind != "mock":
            raise ValueError("mock results require device.kind='mock'")

        if provenance in {Provenance.UNAVAILABLE, Provenance.UNSUPPORTED}:
            if self.latency.samples_ms or self.latency.count > 0:
                raise ValueError("unavailable/unsupported results cannot contain latency samples")
            if not self.limitations and not self.notes:
                raise ValueError("unavailable/unsupported results must state a reason")

        if self.power.status == "measured":
            if self.device.kind != "sima":
                raise ValueError("power can only be measured on the SiMa device")
            if not self.power.source:
                raise ValueError("measured power requires a telemetry source")
            if self.power.watts is None:
                raise ValueError("measured power requires watts")

        if self.accuracy.status == "measured" and not measured:
            raise ValueError("accuracy cannot be measured without measured provenance")

        if measured and self.model.sha256 is None:
            raise ValueError("measured results must identify the model SHA256")

        return self


def validate_bundle(payload: dict[str, Any]) -> BenchmarkBundle:
    """Parse an untrusted mapping into a validated bundle."""
    return BenchmarkBundle.model_validate(payload)


def load_bundle(path: Path) -> BenchmarkBundle:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("result bundle must be a JSON object")
    return validate_bundle(payload)


def canonical_bundle_json(bundle: BenchmarkBundle) -> str:
    """Canonical JSON used for dedupe and evidence hashes.

    The optional ``bundle_sha256`` field is excluded so that a bundle's hash is
    identical before and after the hash is written into the file.
    """
    payload = bundle.model_dump(mode="json")
    payload.pop("bundle_sha256", None)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def result_bundle_sha256(bundle: BenchmarkBundle) -> str:
    return hashlib.sha256(canonical_bundle_json(bundle).encode("utf-8")).hexdigest()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()
