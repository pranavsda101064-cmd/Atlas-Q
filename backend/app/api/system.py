"""Health and system information routes."""

from __future__ import annotations

import platform
import sys
from typing import Any

import psutil
from fastapi import APIRouter, Request

from atlasq import __version__
from atlasq.benchmarks.registry import sync_workspace
from atlasq.config import Settings
from atlasq.hardware import build_adapters
from backend.app.deps import DbSession, SettingsDep
from backend.app.schemas import SyncResponse

router = APIRouter(tags=["system"])


@router.get("/api/health")
def health(request: Request) -> dict[str, Any]:
    settings: Settings = request.app.state.settings
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": __version__,
        "environment": settings.env,
    }


@router.get("/api/system/info")
def system_info(request: Request) -> dict[str, Any]:
    settings: Settings = request.app.state.settings
    memory = psutil.virtual_memory()
    adapters = build_adapters(settings)
    return {
        "app": settings.app_name,
        "version": __version__,
        "environment": settings.env,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_count": psutil.cpu_count(logical=True),
        "memory_total_bytes": memory.total,
        "paths": {
            "data_root": str(settings.data_root),
            "artifact_root": str(settings.artifact_root),
            "database_url": settings.database_url,
        },
        "sima_remote_enabled": settings.sima_remote_enabled,
        "hardware": [adapter.to_dict() for adapter in adapters],
    }


@router.post("/api/system/sync", response_model=SyncResponse)
def sync_artifacts(db: DbSession, settings: SettingsDep) -> dict[str, Any]:
    """Re-scan committed manifests/configs/result bundles into the database."""
    return sync_workspace(db, artifact_root=settings.artifact_root)
