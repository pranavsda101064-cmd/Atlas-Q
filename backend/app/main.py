"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from atlasq import __version__
from atlasq.config import Settings, get_settings
from atlasq.db import Database
from atlasq.jobs import JobManager
from backend.app.api import datasets, hardware, jobs, models, system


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
