"""Async job queue service using arq (Redis-backed)."""

import json
from datetime import datetime
from typing import Any

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from app.core.settings import get_settings


async def get_redis_pool() -> ArqRedis:
    """Get Redis connection pool for arq."""
    settings = get_settings()
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    return await create_pool(redis_settings)


async def enqueue_agent_job(
    job_id: str,
    agent_type: str,
    session_id: str,
    input_data: dict[str, Any],
) -> str:
    """Enqueue an agent job for background processing.

    Args:
        job_id: Database job ID.
        agent_type: Type of agent to run.
        session_id: Session ID.
        input_data: Input data for the agent.

    Returns:
        Arq job ID.
    """
    redis = await get_redis_pool()
    arq_job = await redis.enqueue_job(
        "run_agent_job",
        job_id=job_id,
        agent_type=agent_type,
        session_id=session_id,
        input_data=input_data,
    )
    await redis.close()
    return arq_job.job_id if arq_job else ""


async def enqueue_critique_batch(
    session_id: str,
    draft_id: str,
    job_ids: list[str],
    agent_types: list[str],
) -> list[str]:
    """Enqueue multiple critique jobs.

    Args:
        session_id: Session ID.
        draft_id: Draft ID to critique.
        job_ids: Database job IDs.
        agent_types: Agent types for each job.

    Returns:
        List of arq job IDs.
    """
    redis = await get_redis_pool()
    arq_job_ids = []

    for job_id, agent_type in zip(job_ids, agent_types):
        arq_job = await redis.enqueue_job(
            "run_agent_job",
            job_id=job_id,
            agent_type=agent_type,
            session_id=session_id,
            input_data={"draft_id": draft_id},
        )
        if arq_job:
            arq_job_ids.append(arq_job.job_id)

    await redis.close()
    return arq_job_ids


# Worker functions (run by arq workers)
async def run_agent_job(
    ctx: dict,
    job_id: str,
    agent_type: str,
    session_id: str,
    input_data: dict[str, Any],
) -> dict[str, Any]:
    """Worker function to execute an agent job.

    Args:
        ctx: Arq context with database session.
        job_id: Database job ID.
        agent_type: Type of agent to run.
        session_id: Session ID.
        input_data: Input data for the agent.

    Returns:
        Job result.
    """
    from app.agents.runner import AgentRunner
    from app.core.database import get_session_factory
    from app.models.database import JobStatus
    from app.services import job_service

    session_factory = get_session_factory()

    async with session_factory() as db:
        try:
            # Update job status to running
            await job_service.update_job_status(db, job_id, JobStatus.RUNNING)
            await db.commit()

            # Run the agent
            runner = AgentRunner()
            result = await runner.run(
                agent_type=agent_type,
                session_id=session_id,
                job_id=job_id,
                input_data=input_data,
            )

            # Store output and update status
            await job_service.create_output(
                db,
                job_id=job_id,
                output_type=result["output_type"],
                content=result["content"],
                metadata_json=json.dumps(result.get("metadata", {})),
            )
            await job_service.update_job_status(db, job_id, JobStatus.COMPLETED)
            await db.commit()

            return {"success": True, "job_id": job_id}

        except Exception as e:
            await job_service.update_job_status(
                db, job_id, JobStatus.FAILED, error_message=str(e)
            )
            await db.commit()
            return {"success": False, "job_id": job_id, "error": str(e)}


async def startup(ctx: dict) -> None:
    """Worker startup hook."""
    from app.core.database import init_database
    from app.core.settings import get_settings

    settings = get_settings()
    init_database(settings)


async def shutdown(ctx: dict) -> None:
    """Worker shutdown hook."""
    pass


# Worker settings
class WorkerSettings:
    """Arq worker settings."""

    functions = [run_agent_job]
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 10
    job_timeout = 300  # 5 minutes

    @staticmethod
    def redis_settings() -> RedisSettings:
        settings = get_settings()
        return RedisSettings.from_dsn(settings.redis_url)
