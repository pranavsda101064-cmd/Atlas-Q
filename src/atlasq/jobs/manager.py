"""Persistent in-process job manager.

Jobs are stored in SQLite so the UI can list them after a restart. The current
worker is in-process; a later milestone can move execution to a separate worker
without changing the API contract.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from atlasq.db.models import Job, utcnow

TERMINAL_STATUSES = {"succeeded", "failed", "cancelled", "interrupted"}

JobRunner = Callable[["JobContext"], Awaitable[dict[str, Any] | None]]


@dataclass
class JobContext:
    job_id: str
    session_factory: sessionmaker[Session]

    def update(
        self,
        *,
        stage: str | None = None,
        progress: int | None = None,
        result: dict[str, Any] | None = None,
    ) -> None:
        with self.session_factory() as session:
            job = session.get(Job, self.job_id)
            if job is None:
                return
            if stage is not None:
                job.stage = stage
            if progress is not None:
                job.progress = max(0, min(100, progress))
            if result is not None:
                job.result = result
            job.updated_at = utcnow()
            session.commit()


class JobManager:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self.session_factory = session_factory
        self._tasks: dict[str, asyncio.Task[None]] = {}

    def create_job(self, job_type: str, payload: dict[str, Any] | None = None) -> Job:
        with self.session_factory() as session:
            job = Job(type=job_type, payload=payload or {})
            session.add(job)
            session.commit()
            session.refresh(job)
            return job

    def submit(
        self,
        job_type: str,
        payload: dict[str, Any] | None,
        runner: JobRunner,
    ) -> Job:
        job = self.create_job(job_type, payload)
        task = asyncio.create_task(self._run(job.id, runner), name=f"atlasq-job-{job.id}")
        self._tasks[job.id] = task
        task.add_done_callback(lambda _task: self._tasks.pop(job.id, None))
        return job

    async def _run(self, job_id: str, runner: JobRunner) -> None:
        self._update_job(
            job_id,
            status="running",
            stage="starting",
            progress=1,
            started_at=datetime.now(UTC),
        )
        context = JobContext(job_id=job_id, session_factory=self.session_factory)
        try:
            result = await runner(context)
        except asyncio.CancelledError:
            self._update_job(
                job_id,
                status="cancelled",
                stage="cancelled",
                error="Cancelled by user.",
                finished_at=datetime.now(UTC),
            )
            raise
        except Exception as exc:  # noqa: BLE001 - job failures must be recorded
            self._update_job(
                job_id,
                status="failed",
                stage="failed",
                error=f"{type(exc).__name__}: {exc}",
                finished_at=datetime.now(UTC),
            )
        else:
            self._update_job(
                job_id,
                status="succeeded",
                stage="complete",
                progress=100,
                result=result or {},
                finished_at=datetime.now(UTC),
            )

    def cancel(self, job_id: str) -> bool:
        task = self._tasks.get(job_id)
        if task is not None:
            task.cancel()
            return True
        with self.session_factory() as session:
            job = session.get(Job, job_id)
            if job is None or job.status in TERMINAL_STATUSES:
                return False
            job.status = "cancelled"
            job.stage = "cancelled"
            job.error = "Cancelled by user."
            job.finished_at = datetime.now(UTC)
            job.updated_at = utcnow()
            session.commit()
            return True

    def recover_interrupted_jobs(self) -> int:
        with self.session_factory() as session:
            jobs = session.scalars(
                select(Job).where(Job.status.in_(["queued", "running"]))
            ).all()
            for job in jobs:
                job.status = "interrupted"
                job.stage = "interrupted"
                job.error = "Backend restarted before the job completed."
                job.finished_at = datetime.now(UTC)
                job.updated_at = utcnow()
            session.commit()
            return len(jobs)

    async def wait(self, job_id: str, timeout: float = 10.0) -> Job | None:
        deadline = asyncio.get_running_loop().time() + timeout
        while asyncio.get_running_loop().time() < deadline:
            with self.session_factory() as session:
                job = session.get(Job, job_id)
                if job is None:
                    return None
                session.expunge(job)
            if job.status in TERMINAL_STATUSES:
                return job
            await asyncio.sleep(0.05)
        return None

    def shutdown(self) -> None:
        for task in list(self._tasks.values()):
            if not task.done():
                task.cancel()
        self._tasks.clear()

    def _update_job(self, job_id: str, **values: Any) -> None:
        with self.session_factory() as session:
            job = session.get(Job, job_id)
            if job is None:
                return
            for key, value in values.items():
                setattr(job, key, value)
            job.updated_at = utcnow()
            session.commit()


async def demo_runner(context: JobContext) -> dict[str, Any]:
    """Small deterministic job used by the UI and API smoke tests."""
    steps = [
        ("validating", 10),
        ("preparing", 35),
        ("running", 70),
        ("finalizing", 90),
    ]
    for stage, progress in steps:
        context.update(stage=stage, progress=progress)
        await asyncio.sleep(0.15)
    return {"message": "Demo job completed.", "provenance": "mock"}
