"""Model artifact registry routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from atlasq.db.models import ModelArtifact
from backend.app.deps import DbSession
from backend.app.schemas import ModelCreate, ModelOut

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("", response_model=list[ModelOut])
def list_models(db: DbSession) -> list[ModelArtifact]:
    return list(db.scalars(select(ModelArtifact).order_by(ModelArtifact.created_at.desc())).all())


@router.post("", response_model=ModelOut, status_code=201)
def create_model(payload: ModelCreate, db: DbSession) -> ModelArtifact:
    model = ModelArtifact(**payload.model_dump())
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


@router.get("/{model_id}", response_model=ModelOut)
def get_model(model_id: str, db: DbSession) -> ModelArtifact:
    model = db.get(ModelArtifact, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return model
