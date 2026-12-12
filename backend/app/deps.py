"""FastAPI dependencies."""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from atlasq.config import Settings
from atlasq.jobs import JobManager

if TYPE_CHECKING:
    from atlasq.db import Database


def get_db(request: Request) -> Iterator[Session]:
    database: Database = request.app.state.db
    with database.session() as session:
        yield session


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_job_manager(request: Request) -> JobManager:
    return request.app.state.jobs


DbSession = Annotated[Session, Depends(get_db)]
JobManagerDep = Annotated[JobManager, Depends(get_job_manager)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
