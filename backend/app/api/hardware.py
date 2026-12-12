"""Hardware adapter routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from atlasq.config import Settings
from atlasq.hardware import build_adapters, get_adapter

router = APIRouter(prefix="/api/hardware", tags=["hardware"])


@router.get("")
def list_hardware(request: Request) -> list[dict[str, object]]:
    settings: Settings = request.app.state.settings
    return [adapter.to_dict() for adapter in build_adapters(settings)]


@router.get("/{name}")
def get_hardware(name: str, request: Request) -> dict[str, object]:
    settings: Settings = request.app.state.settings
    adapter = get_adapter(name, settings)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Unknown hardware adapter: {name}")
    return adapter.to_dict()


@router.post("/{name}/audit")
async def audit_hardware(name: str, request: Request) -> dict[str, object]:
    settings: Settings = request.app.state.settings
    adapter = get_adapter(name, settings)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Unknown hardware adapter: {name}")
    return (await adapter.audit()).to_dict()
