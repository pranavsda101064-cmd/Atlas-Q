"""Calibration set routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from atlasq.db.models import CalibrationSet
from backend.app.deps import DbSession
from backend.app.schemas import CalibrationSetOut

router = APIRouter(prefix="/api/calibration", tags=["calibration"])


@router.get("/sets", response_model=list[CalibrationSetOut])
def list_calibration_sets(db: DbSession) -> list[CalibrationSet]:
    return list(
        db.scalars(select(CalibrationSet).order_by(CalibrationSet.name)).all()
    )


@router.get("/sets/{set_id}", response_model=CalibrationSetOut)
def get_calibration_set(set_id: str, db: DbSession) -> CalibrationSet:
    calibration = db.get(CalibrationSet, set_id)
    if calibration is None:
        calibration = db.scalar(select(CalibrationSet).where(CalibrationSet.name == set_id))
    if calibration is None:
        raise HTTPException(status_code=404, detail="Calibration set not found")
    return calibration
