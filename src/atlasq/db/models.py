"""SQLAlchemy ORM entities."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from atlasq.db.base import Base
from atlasq.ids import new_id


def utcnow() -> datetime:
    return datetime.now(UTC)


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("ds"))
    name: Mapped[str] = mapped_column(String(200), index=True)
    version: Mapped[str] = mapped_column(String(80), default="v1")
    source_uri: Mapped[str] = mapped_column(Text, default="")
    license: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    image_count: Mapped[int] = mapped_column(Integer, default=0)
    class_count: Mapped[int] = mapped_column(Integer, default=0)
    classes: Mapped[list[str]] = mapped_column(JSON, default=list)
    manifest: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class ModelArtifact(Base):
    __tablename__ = "model_artifacts"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("mdl"))
    name: Mapped[str] = mapped_column(String(200), index=True)
    framework: Mapped[str] = mapped_column(String(80), default="onnx")
    format: Mapped[str] = mapped_column(String(40), default="onnx")
    path: Mapped[str] = mapped_column(Text, default="")
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    classes: Mapped[list[str]] = mapped_column(JSON, default=list)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("job"))
    type: Mapped[str] = mapped_column(String(80), index=True)
    status: Mapped[str] = mapped_column(String(40), index=True, default="queued")
    stage: Mapped[str] = mapped_column(String(120), default="queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("exp"))
    name: Mapped[str] = mapped_column(String(200), index=True)
    model_id: Mapped[str | None] = mapped_column(
        String(40), ForeignKey("model_artifacts.id"), nullable=True
    )
    dataset_id: Mapped[str | None] = mapped_column(
        String(40), ForeignKey("datasets.id"), nullable=True
    )
    precision: Mapped[str] = mapped_column(String(40), default="fp32")
    calibration_method: Mapped[str | None] = mapped_column(String(80), nullable=True)
    provenance: Mapped[str] = mapped_column(String(40), default="unavailable")
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("bench"))
    experiment_id: Mapped[str | None] = mapped_column(
        String(40), ForeignKey("experiments.id"), nullable=True
    )
    device: Mapped[str] = mapped_column(String(160), default="unknown")
    runtime: Mapped[str] = mapped_column(String(160), default="unknown")
    provenance: Mapped[str] = mapped_column(String(40), default="unavailable")
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CalibrationSet(Base):
    __tablename__ = "calibration_sets"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("cal"))
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    method: Mapped[str] = mapped_column(String(240), default="")
    seed: Mapped[int] = mapped_column(Integer, default=42)
    image_count: Mapped[int] = mapped_column(Integer, default=0)
    defect_boxes: Mapped[int] = mapped_column(Integer, default=0)
    images_with_defects: Mapped[int] = mapped_column(Integer, default=0)
    layout: Mapped[str] = mapped_column(String(20), default="NHWC")
    tensor_shape: Mapped[list[int]] = mapped_column(JSON, default=list)
    tensor_dtype: Mapped[str] = mapped_column(String(40), default="uint8")
    selection_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tensor_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    manifest_path: Mapped[str] = mapped_column(Text, default="")
    manifest_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class QuantizationRun(Base):
    __tablename__ = "quantization_runs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("quant"))
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    precision: Mapped[str] = mapped_column(String(40), default="int8")
    calibration_set: Mapped[str | None] = mapped_column(String(120), nullable=True)
    method: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="prepared")
    provenance: Mapped[str] = mapped_column(String(40), default="unavailable")
    target: Mapped[str] = mapped_column(String(160), default="SiMa.ai Modalix")
    config_path: Mapped[str] = mapped_column(Text, default="")
    config_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CompilationRun(Base):
    __tablename__ = "compilation_runs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("compile"))
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    config_path: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(40), default="not_run")
    provenance: Mapped[str] = mapped_column(String(40), default="unavailable")
    target: Mapped[str] = mapped_column(String(160), default="SiMa.ai Modalix")
    mpk_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    mpk_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    command: Mapped[str | None] = mapped_column(Text, nullable=True)
    log_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
