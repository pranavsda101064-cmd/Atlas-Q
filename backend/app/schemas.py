"""API request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    version: str = "v1"
    source_uri: str = ""
    license: str | None = None
    sha256: str | None = Field(default=None, pattern=r"^[a-fA-F0-9]{64}$")
    image_count: int = Field(default=0, ge=0)
    class_count: int = Field(default=0, ge=0)
    classes: list[str] = Field(default_factory=list)
    manifest: dict[str, Any] = Field(default_factory=dict)


class DatasetOut(ORMModel):
    id: str
    name: str
    version: str
    source_uri: str
    license: str | None
    sha256: str | None
    image_count: int
    class_count: int
    classes: list[str]
    manifest: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ModelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    framework: str = "onnx"
    format: str = "onnx"
    path: str = ""
    sha256: str | None = Field(default=None, pattern=r"^[a-fA-F0-9]{64}$")
    size_bytes: int = Field(default=0, ge=0)
    classes: list[str] = Field(default_factory=list)
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class ModelOut(ORMModel):
    id: str
    name: str
    framework: str
    format: str
    path: str
    sha256: str | None
    size_bytes: int
    classes: list[str]
    metadata_json: dict[str, Any]
    created_at: datetime


class JobOut(ORMModel):
    id: str
    type: str
    status: str
    stage: str
    progress: int
    payload: dict[str, Any]
    result: dict[str, Any] | None
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    updated_at: datetime


class DemoJobCreate(BaseModel):
    message: str = "ATLAS-Q demo job"


class HardwareOut(BaseModel):
    name: str
    kind: str
    description: str
    available: bool
    provenance: str


class HardwareAuditOut(BaseModel):
    adapter: str
    available: bool
    provenance: str
    checks: dict[str, Any]
    notes: list[str]


class CalibrationSetOut(ORMModel):
    id: str
    name: str
    method: str
    seed: int
    image_count: int
    defect_boxes: int
    images_with_defects: int
    layout: str
    tensor_shape: list[int]
    tensor_dtype: str
    selection_sha256: str | None
    tensor_sha256: str | None
    manifest_path: str
    manifest_json: dict[str, Any]
    created_at: datetime


class QuantizationRunOut(ORMModel):
    id: str
    name: str
    precision: str
    calibration_set: str | None
    method: str | None
    status: str
    provenance: str
    target: str
    config_path: str
    config_sha256: str | None
    config_json: dict[str, Any]
    created_at: datetime


class CompilationRunOut(ORMModel):
    id: str
    name: str
    config_path: str
    status: str
    provenance: str
    target: str
    mpk_path: str | None
    mpk_sha256: str | None
    command: str | None
    log_path: str | None
    request_json: dict[str, Any]
    created_at: datetime


class BenchmarkRunOut(ORMModel):
    id: str
    experiment_id: str | None
    device: str
    runtime: str
    provenance: str
    metrics_json: dict[str, Any]
    raw_json: dict[str, Any]
    created_at: datetime


class ExperimentOut(ORMModel):
    id: str
    name: str
    model_id: str | None
    dataset_id: str | None
    precision: str
    calibration_method: str | None
    provenance: str
    config_json: dict[str, Any]
    created_at: datetime


class ResultImportRequest(BaseModel):
    bundle: dict[str, Any] | None = None
    path: str | None = None

    @model_validator(mode="after")
    def _one_source(self) -> ResultImportRequest:
        if bool(self.bundle) == bool(self.path):
            raise ValueError("provide exactly one of 'bundle' or 'path'")
        return self


class ResultImportResponse(BaseModel):
    imported: bool
    bundle_sha256: str
    run: BenchmarkRunOut


class SyncResponse(BaseModel):
    workspace: str
    artifact_root: str
    config_root: str
    counts: dict[str, int]
    warnings: list[str]


class ReportSummaryOut(BaseModel):
    generated_at: str
    summary: dict[str, int]
    limitations: list[str]
    evidence_digest: str

