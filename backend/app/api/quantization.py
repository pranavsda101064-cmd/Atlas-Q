"""Quantization request routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from atlasq.db.models import QuantizationRun
from backend.app.deps import DbSession
from backend.app.schemas import QuantizationRunOut

router = APIRouter(prefix="/api/quantization", tags=["quantization"])


@router.get("/runs", response_model=list[QuantizationRunOut])
def list_quantization_runs(db: DbSession) -> list[QuantizationRun]:
    return list(
        db.scalars(select(QuantizationRun).order_by(QuantizationRun.name)).all()
    )


@router.get("/runs/{run_id}", response_model=QuantizationRunOut)
def get_quantization_run(run_id: str, db: DbSession) -> QuantizationRun:
    run = db.get(QuantizationRun, run_id)
    if run is None:
        run = db.scalar(select(QuantizationRun).where(QuantizationRun.name == run_id))
    if run is None:
        raise HTTPException(status_code=404, detail="Quantization run not found")
    return run
