"""Deployment readiness route (read-only)."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select

from atlasq.db.models import BenchmarkRun, CompilationRun
from atlasq.deployment import build_readiness
from atlasq.provenance import Provenance
from backend.app.deps import DbSession, SettingsDep

router = APIRouter(prefix="/api/deployment", tags=["deployment"])


@router.get("/readiness")
def get_readiness(db: DbSession, settings: SettingsDep) -> dict[str, object]:
    compile_records = db.scalar(select(func.count()).select_from(CompilationRun)) or 0
    benchmark_count = (
        db.scalar(
            select(func.count())
            .select_from(BenchmarkRun)
            .where(BenchmarkRun.provenance == str(Provenance.MEASURED_HARDWARE))
        )
        or 0
    )
    mpk_artifacts = len(list((settings.artifact_root / "sima").rglob("*.mpk")))
    return build_readiness(
        artifact_root=settings.artifact_root,
        compile_records=int(compile_records),
        mpk_artifacts=mpk_artifacts,
        measured_hardware_benchmarks=int(benchmark_count),
    )
