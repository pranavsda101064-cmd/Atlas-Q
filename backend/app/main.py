"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from atlasq import __version__
from atlasq.benchmarks.registry import sync_workspace
from atlasq.config import Settings, get_settings
from atlasq.db import Database
from atlasq.jobs import JobManager
from backend.app.api import (
    benchmarks,
    calibration,
    compilation,
    datasets,
    deployment,
    hardware,
    jobs,
    models,
    quantization,
    reports,
    system,
    training,
)
from backend.app.api import settings as settings_api


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app_settings.ensure_directories()
        database = Database(app_settings.database_url)
        database.create_all()
        job_manager = JobManager(database.session_factory)
        recovered = job_manager.recover_interrupted_jobs()
        app.state.settings = app_settings
        app.state.db = database
        app.state.jobs = job_manager
        app.state.recovered_jobs = recovered
        app.state.sync_report = None
        if app_settings.sync_on_startup:
            with database.session() as session:
                try:
                    app.state.sync_report = sync_workspace(
                        session, artifact_root=app_settings.artifact_root
                    )
                except Exception as exc:  # noqa: BLE001 - startup must stay usable
                    session.rollback()
                    app.state.sync_report = {
                        "error": f"{type(exc).__name__}: {exc}",
                        "warnings": ["Workspace artifact sync failed."],
                    }
        try:
            yield
        finally:
            job_manager.shutdown()

    app = FastAPI(
        title=app_settings.app_name,
        description="Edge AI quantization and benchmarking laboratory.",
        version=__version__,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(system.router)
    app.include_router(hardware.router)
    app.include_router(datasets.router)
    app.include_router(models.router)
    app.include_router(calibration.router)
    app.include_router(quantization.router)
    app.include_router(compilation.router)
    app.include_router(training.router)
    app.include_router(deployment.router)
    app.include_router(settings_api.router)
    app.include_router(benchmarks.router)
    app.include_router(reports.router)
    app.include_router(jobs.router)

    @app.get("/")
    def root() -> dict[str, Any]:
        return {
            "app": app_settings.app_name,
            "version": __version__,
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()
