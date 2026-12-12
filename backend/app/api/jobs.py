"""Job routes and Server-Sent Events."""

from __future__ import annotations

import asyncio
import json
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from atlasq.db.models import Job
from atlasq.jobs import demo_runner
from atlasq.jobs.manager import TERMINAL_STATUSES
from backend.app.deps import DbSession, JobManagerDep
from backend.app.schemas import DemoJobCreate, JobOut

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_jobs(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[Job]:
    statement = select(Job).order_by(Job.created_at.desc()).limit(limit)
    return list(db.scalars(statement).all())


@router.post("/demo", response_model=JobOut, status_code=202)
async def create_demo_job(
    payload: DemoJobCreate,
    jobs: JobManagerDep,
) -> Job:
    return jobs.submit("demo", payload.model_dump(), demo_runner)


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str, db: DbSession) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/{job_id}/cancel", response_model=JobOut)
def cancel_job(
    job_id: str,
    jobs: JobManagerDep,
    db: DbSession,
) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status in TERMINAL_STATUSES:
        raise HTTPException(status_code=409, detail=f"Job is already {job.status}")
    jobs.cancel(job_id)
    db.expire_all()
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/{job_id}/events")
async def job_events(job_id: str, request: Request) -> StreamingResponse:
    database = request.app.state.db
    with database.session() as session:
        existing = session.get(Job, job_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        last_payload: dict[str, Any] | None = None
        last_status: str | None = None
        while True:
            if await request.is_disconnected():
                break
            with database.session() as session:
                job = session.get(Job, job_id)
                if job is None:
                    yield 'event: error\ndata: {"detail":"Job not found"}\n\n'
                    break
                payload = JobOut.model_validate(job).model_dump(mode="json")
                status = job.status
            if payload != last_payload:
                yield f"data: {json.dumps(payload)}\n\n"
                last_payload = payload
                last_status = status
            if status in TERMINAL_STATUSES:
                break
            await asyncio.sleep(0.5)
        if last_status in TERMINAL_STATUSES:
            yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
