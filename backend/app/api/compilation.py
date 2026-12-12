"""Compilation request routes and ONNX inspection."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from atlasq.db.models import CompilationRun
from backend.app.deps import DbSession, SettingsDep
from backend.app.schemas import CompilationRunOut

router = APIRouter(prefix="/api/compilation", tags=["compilation"])


@router.get("/inspection")
def get_inspection(settings: SettingsDep) -> dict[str, Any]:
    path = settings.artifact_root / "sima" / "faultseg_yolov8n_onnx_inspection.json"
    if not path.exists():
        return {
            "status": "unavailable",
            "reason": f"inspection artifact not found at {path.as_posix()}",
        }
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="inspection artifact is not an object")
    return {"status": "available", "path": path.as_posix(), **payload}


@router.get("/runs", response_model=list[CompilationRunOut])
def list_compilation_runs(db: DbSession) -> list[CompilationRun]:
    return list(
        db.scalars(select(CompilationRun).order_by(CompilationRun.created_at.desc())).all()
    )


@router.get("/runs/{run_id}", response_model=CompilationRunOut)
def get_compilation_run(run_id: str, db: DbSession) -> CompilationRun:
    run = db.get(CompilationRun, run_id)
    if run is None:
        run = db.scalar(select(CompilationRun).where(CompilationRun.name == run_id))
    if run is None:
        raise HTTPException(status_code=404, detail="Compilation run not found")
    return run
