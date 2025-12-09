"""Agent job management service."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.database import AgentJob, AgentOutput, AgentType, JobStatus
from app.models.schemas import AgentJobCreate
from app.services.storage import get_storage_service


async def create_job(
    db: AsyncSession,
    session_id: str,
    data: AgentJobCreate,
) -> AgentJob:
    """Create a new agent job.

    Args:
        db: Database session.
        session_id: Session ID.
        data: Job creation data.

    Returns:
        Created job.
    """
    job = AgentJob(
        session_id=session_id,
        agent_type=data.agent_type.value,
        input_draft_id=data.input_draft_id,
        status=JobStatus.PENDING.value,
    )
    db.add(job)
    await db.flush()
    return job


async def get_job(db: AsyncSession, job_id: str) -> AgentJob | None:
    """Get a job by ID.

    Args:
        db: Database session.
        job_id: Job ID.

    Returns:
        Job or None if not found.
    """
    result = await db.execute(select(AgentJob).where(AgentJob.id == job_id))
    return result.scalar_one_or_none()


async def get_job_with_outputs(db: AsyncSession, job_id: str) -> AgentJob | None:
    """Get a job with its outputs.

    Args:
        db: Database session.
        job_id: Job ID.

    Returns:
        Job with outputs or None.
    """
    result = await db.execute(
        select(AgentJob).where(AgentJob.id == job_id).options(selectinload(AgentJob.outputs))
    )
    return result.scalar_one_or_none()


async def list_jobs(
    db: AsyncSession,
    session_id: str,
    status: JobStatus | None = None,
    agent_type: AgentType | None = None,
) -> list[AgentJob]:
    """List jobs for a session.

    Args:
        db: Database session.
        session_id: Session ID.
        status: Optional status filter.
        agent_type: Optional agent type filter.

    Returns:
        List of jobs.
    """
    query = select(AgentJob).where(AgentJob.session_id == session_id)

    if status:
        query = query.where(AgentJob.status == status.value)
    if agent_type:
        query = query.where(AgentJob.agent_type == agent_type.value)

    query = query.order_by(AgentJob.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


async def update_job_status(
    db: AsyncSession,
    job_id: str,
    status: JobStatus,
    error_message: str | None = None,
) -> AgentJob | None:
    """Update job status.

    Args:
        db: Database session.
        job_id: Job ID.
        status: New status.
        error_message: Optional error message.

    Returns:
        Updated job or None.
    """
    job = await get_job(db, job_id)
    if not job:
        return None

    job.status = status.value

    if status == JobStatus.RUNNING:
        job.started_at = datetime.utcnow()
    elif status in (JobStatus.COMPLETED, JobStatus.FAILED):
        job.completed_at = datetime.utcnow()

    if error_message:
        job.error_message = error_message

    await db.flush()
    return job


async def increment_retry_count(db: AsyncSession, job_id: str) -> AgentJob | None:
    """Increment job retry count.

    Args:
        db: Database session.
        job_id: Job ID.

    Returns:
        Updated job or None.
    """
    job = await get_job(db, job_id)
    if not job:
        return None

    job.retry_count += 1
    job.status = JobStatus.PENDING.value
    job.error_message = None
    await db.flush()
    return job


async def create_output(
    db: AsyncSession,
    job_id: str,
    output_type: str,
    content: str,
    metadata_json: str | None = None,
) -> AgentOutput:
    """Create an agent output.

    Args:
        db: Database session.
        job_id: Job ID.
        output_type: Type of output.
        content: Output content.
        metadata_json: Optional metadata JSON.

    Returns:
        Created output.
    """
    output = AgentOutput(
        job_id=job_id,
        output_type=output_type,
        content=content,
        metadata_json=metadata_json,
    )
    db.add(output)
    await db.flush()

    # Save to file storage
    job = await get_job(db, job_id)
    if job:
        storage = get_storage_service()
        storage.save_agent_output(job.session_id, job_id, output.id, output_type, content)

    return output


async def get_outputs_for_job(db: AsyncSession, job_id: str) -> list[AgentOutput]:
    """Get all outputs for a job.

    Args:
        db: Database session.
        job_id: Job ID.

    Returns:
        List of outputs.
    """
    result = await db.execute(
        select(AgentOutput)
        .where(AgentOutput.job_id == job_id)
        .order_by(AgentOutput.created_at)
    )
    return list(result.scalars().all())


async def get_session_outputs(
    db: AsyncSession,
    session_id: str,
    output_type: str | None = None,
) -> list[AgentOutput]:
    """Get all outputs for a session.

    Args:
        db: Database session.
        session_id: Session ID.
        output_type: Optional output type filter.

    Returns:
        List of outputs.
    """
    query = (
        select(AgentOutput)
        .join(AgentJob)
        .where(AgentJob.session_id == session_id)
    )

    if output_type:
        query = query.where(AgentOutput.output_type == output_type)

    query = query.order_by(AgentOutput.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


async def check_jobs_status(db: AsyncSession, job_ids: list[str]) -> dict[str, bool]:
    """Check status of multiple jobs.

    Args:
        db: Database session.
        job_ids: List of job IDs.

    Returns:
        Dict with all_completed and has_errors flags.
    """
    if not job_ids:
        return {"all_completed": True, "has_errors": False}

    result = await db.execute(select(AgentJob).where(AgentJob.id.in_(job_ids)))
    jobs = list(result.scalars().all())

    all_completed = all(
        j.status in (JobStatus.COMPLETED.value, JobStatus.FAILED.value) for j in jobs
    )
    has_errors = any(j.status == JobStatus.FAILED.value for j in jobs)

    return {"all_completed": all_completed, "has_errors": has_errors}
