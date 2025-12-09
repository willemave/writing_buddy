"""Agent job API endpoints."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.core.database import DbSession
from app.models.database import AgentType, JobStatus
from app.models.schemas import (
    AgentJobCreate,
    AgentJobDetailResponse,
    AgentJobResponse,
    AgentOutputResponse,
    JobStatusResponse,
)
from app.services import job_service, session_service

router = APIRouter(prefix="/sessions/{session_id}/jobs", tags=["jobs"])


@router.post("", response_model=AgentJobResponse, status_code=201)
async def create_job(
    db: DbSession,
    session_id: str,
    data: AgentJobCreate,
) -> AgentJobResponse:
    """Create a new agent job.

    Args:
        db: Database session.
        session_id: Session ID.
        data: Job creation data.

    Returns:
        Created job.

    Raises:
        HTTPException: If session not found.
    """
    session = await session_service.get_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    job = await job_service.create_job(db, session_id, data)
    return AgentJobResponse.model_validate(job)


@router.get("", response_model=list[AgentJobResponse])
async def list_jobs(
    db: DbSession,
    session_id: str,
    status: Annotated[JobStatus | None, Query()] = None,
    agent_type: Annotated[AgentType | None, Query()] = None,
) -> list[AgentJobResponse]:
    """List jobs for a session.

    Args:
        db: Database session.
        session_id: Session ID.
        status: Optional status filter.
        agent_type: Optional agent type filter.

    Returns:
        List of jobs.
    """
    jobs = await job_service.list_jobs(db, session_id, status, agent_type)
    return [AgentJobResponse.model_validate(j) for j in jobs]


@router.get("/status", response_model=JobStatusResponse)
async def check_jobs_status(
    db: DbSession,
    session_id: str,
    job_ids: Annotated[list[str], Query()],
) -> JobStatusResponse:
    """Check status of multiple jobs.

    Args:
        db: Database session.
        session_id: Session ID.
        job_ids: List of job IDs to check.

    Returns:
        Status summary.
    """
    jobs = await job_service.list_jobs(db, session_id)
    filtered_jobs = [j for j in jobs if j.id in job_ids]

    status = await job_service.check_jobs_status(db, job_ids)

    return JobStatusResponse(
        jobs=[AgentJobResponse.model_validate(j) for j in filtered_jobs],
        all_completed=status["all_completed"],
        has_errors=status["has_errors"],
    )


@router.get("/{job_id}", response_model=AgentJobDetailResponse)
async def get_job(
    db: DbSession,
    session_id: str,
    job_id: str,
) -> AgentJobDetailResponse:
    """Get a job with its outputs.

    Args:
        db: Database session.
        session_id: Session ID.
        job_id: Job ID.

    Returns:
        Job with outputs.

    Raises:
        HTTPException: If job not found.
    """
    job = await job_service.get_job_with_outputs(db, job_id)
    if not job or job.session_id != session_id:
        raise HTTPException(status_code=404, detail="Job not found")

    return AgentJobDetailResponse.model_validate(job)


@router.get("/{job_id}/outputs", response_model=list[AgentOutputResponse])
async def get_job_outputs(
    db: DbSession,
    session_id: str,
    job_id: str,
) -> list[AgentOutputResponse]:
    """Get outputs for a job.

    Args:
        db: Database session.
        session_id: Session ID.
        job_id: Job ID.

    Returns:
        List of outputs.

    Raises:
        HTTPException: If job not found.
    """
    job = await job_service.get_job(db, job_id)
    if not job or job.session_id != session_id:
        raise HTTPException(status_code=404, detail="Job not found")

    outputs = await job_service.get_outputs_for_job(db, job_id)
    return [AgentOutputResponse.model_validate(o) for o in outputs]
