"""Report API routes."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import Response
from sqlalchemy import select

from atlasq.db.models import BenchmarkRun, CompilationRun, Experiment
from atlasq.reports import (
    REPORT_FORMATS,
    build_report_payload,
    render_report,
    report_bundle_digest,
)
from backend.app.deps import DbSession, SettingsDep
from backend.app.schemas import ReportSummaryOut

router = APIRouter(tags=["reports"])

MEDIA_TYPES = {
    "json": "application/json",
    "csv": "text/csv",
    "markdown": "text/markdown",
    "html": "text/html",
}
EXTENSIONS = {"json": "json", "csv": "csv", "markdown": "md", "html": "html"}
ReportFormat = Literal["json", "csv", "markdown", "html"]


def _collect(db: DbSession) -> tuple[list[BenchmarkRun], list[Experiment], list[CompilationRun]]:
    runs = list(db.scalars(select(BenchmarkRun).order_by(BenchmarkRun.created_at.desc())).all())
    experiments = list(db.scalars(select(Experiment)).all())
    compilations = list(db.scalars(select(CompilationRun)).all())
    return runs, experiments, compilations


@router.get("/api/reports/summary", response_model=ReportSummaryOut)
def report_summary(db: DbSession) -> ReportSummaryOut:
    runs, experiments, compilations = _collect(db)
    payload = build_report_payload(runs, experiments, compilations)
    return ReportSummaryOut(
        generated_at=payload["generated_at"],
        summary=payload["summary"],
        limitations=payload["limitations"],
        evidence_digest=report_bundle_digest(runs),
    )


@router.get("/api/reports/export")
def export_report(
    db: DbSession,
    settings: SettingsDep,
    fmt: Annotated[ReportFormat, Query(alias="format")] = "markdown",
) -> Response:
    runs, experiments, compilations = _collect(db)
    payload = build_report_payload(runs, experiments, compilations)
    body = render_report(payload, fmt)
    digest = report_bundle_digest(runs)
    artifact_root = Path(settings.artifact_root) / "reports"
    stem = f"atlasq_report_{payload['generated_at'][:19].replace(':', '').replace('-', '')}"
    artifact_root.mkdir(parents=True, exist_ok=True)
    (artifact_root / f"{stem}.{EXTENSIONS[fmt]}").write_text(body, encoding="utf-8")
    return Response(
        content=body,
        media_type=MEDIA_TYPES[fmt],
        headers={
            "Content-Disposition": f'attachment; filename="{stem}.{EXTENSIONS[fmt]}"',
            "X-Atlasq-Evidence-Digest": digest,
            "X-Atlasq-Report-Schema": payload["schema_version"],
        },
    )


@router.get("/api/reports/formats", response_model=list[str])
def report_formats() -> list[str]:
    return list(REPORT_FORMATS)
