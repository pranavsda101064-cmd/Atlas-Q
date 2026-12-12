"""API request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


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
