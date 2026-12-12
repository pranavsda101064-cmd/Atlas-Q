"""Benchmark runs, experiment comparison, and result-bundle import."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import ValidationError
from sqlalchemy import select

from atlasq.benchmarks.bundle import load_bundle, result_bundle_sha256, validate_bundle
from atlasq.benchmarks.importing import import_result_bundle, resolve_import_path
from atlasq.db.models import BenchmarkRun, Experiment
from atlasq.paths import repo_root
from backend.app.deps import DbSession, SettingsDep
from backend.app.schemas import (
    BenchmarkRunOut,
    ExperimentOut,
    ResultImportRequest,
    ResultImportResponse,
)

router = APIRouter(tags=["benchmarks"])


def _validation_detail(exc: ValidationError) -> list[dict[str, object]]:
    """Serialize pydantic errors without non-JSON context objects."""
    return [
        {
            "loc": list(error["loc"]),
            "msg": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]


@router.get("/api/benchmarks/runs", response_model=list[BenchmarkRunOut])
def list_benchmark_runs(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[BenchmarkRun]:
    return list(
        db.scalars(
            select(BenchmarkRun).order_by(BenchmarkRun.created_at.desc()).limit(limit)
        ).all()
    )


@router.get("/api/benchmarks/runs/{run_id}", response_model=BenchmarkRunOut)
def get_benchmark_run(run_id: str, db: DbSession) -> BenchmarkRun:
    run = db.get(BenchmarkRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Benchmark run not found")
    return run


@router.get("/api/experiments", response_model=list[ExperimentOut])
def list_experiments(db: DbSession) -> list[Experiment]:
    return list(db.scalars(select(Experiment).order_by(Experiment.created_at.desc())).all())


@router.post("/api/results/import", response_model=ResultImportResponse)
def import_result(
    payload: ResultImportRequest,
    db: DbSession,
    settings: SettingsDep,
) -> ResultImportResponse:
    source_path: Path | None = None
    try:
        if payload.bundle is not None:
            bundle = validate_bundle(payload.bundle)
        else:
            assert payload.path is not None
            roots = [
                repo_root(),
                Path(settings.artifact_root).resolve(),
                Path(settings.data_root).resolve(),
            ]
            source_path = resolve_import_path(payload.path, roots=roots)
            if not source_path.is_file():
                raise ValueError(f"result bundle not found: {source_path}")
            bundle = load_bundle(source_path)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=_validation_detail(exc)) from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    run, created = import_result_bundle(db, bundle, source_path=source_path)
    return ResultImportResponse(
        imported=created,
        bundle_sha256=result_bundle_sha256(bundle),
        run=BenchmarkRunOut.model_validate(run),
    )
