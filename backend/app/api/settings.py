"""Read-only settings and environment inventory."""

from __future__ import annotations

import platform
import sys
from typing import Any

import psutil
from fastapi import APIRouter, Request

from atlasq import __version__
from atlasq.config import Settings
from atlasq.hardware import build_adapters

router = APIRouter(prefix="/api/settings", tags=["settings"])

SECRET_FIELDS = ("sima_ssh_key",)


def _mask(value: str | None) -> str | None:
    """Never return SSH key material through the API; report only that it is set."""
    if not value:
        return None
    return f"set ({len(value)} chars)"


@router.get("")
def get_settings(request: Request) -> dict[str, Any]:
    settings: Settings = request.app.state.settings
    memory = psutil.virtual_memory()
    adapters = build_adapters(settings)
    return {
        "app": settings.app_name,
        "version": __version__,
        "environment": settings.env,
        "log_level": settings.log_level,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_count": psutil.cpu_count(logical=True),
        "memory_total_bytes": memory.total,
        "paths": {
            "data_root": str(settings.data_root),
            "artifact_root": str(settings.artifact_root),
            "database_url": settings.database_url,
        },
        "database_kind": settings.database_url.split(":", 1)[0],
        "remote_execution": {
            "sima_remote_enabled": settings.sima_remote_enabled,
            "sima_ssh_host": settings.sima_ssh_host,
            "sima_ssh_user": settings.sima_ssh_user,
            "sima_ssh_key": _mask(settings.sima_ssh_key),
            "sima_devkit_host": settings.sima_devkit_host,
        },
        "defaults": {
            "default_page_size": settings.default_page_size,
            "sync_on_startup": settings.sync_on_startup,
            "cors_origins": settings.cors_origins,
        },
        "hardware": [adapter.to_dict() for adapter in adapters],
        "notes": [
            "Secrets are never returned; key material is reported as set or unset only.",
            "Remote execution is disabled by default and no SSH connection is attempted.",
        ],
    }


@router.get("/versions")
def get_versions() -> dict[str, Any]:
    """Report the versions of the optional toolchain packages that are installed."""
    from importlib.metadata import PackageNotFoundError, version

    packages = (
        "atlasq",
        "fastapi",
        "sqlalchemy",
        "pydantic",
        "torch",
        "ultralytics",
        "onnx",
        "onnxruntime",
        "numpy",
        "sima",
        "sima-cli",
        "palette",
        "neat",
    )
    found: dict[str, str | None] = {}
    for name in packages:
        try:
            found[name] = version(name)
        except PackageNotFoundError:
            found[name] = None
    return {
        "packages": found,
        "missing": [name for name, value in found.items() if value is None],
        "note": "Missing SiMa packages are expected off the DevKit and are reported as null.",
    }
