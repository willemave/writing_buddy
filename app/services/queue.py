"""Simple background task processing using FastAPI BackgroundTasks."""

import asyncio
import json
from typing import Any

from app.models.database import JobStatus


async def run_agent_job_async(
    job_id: str,
    agent_type: str,
    session_id: str,
    input_data: dict[str, Any],
) -> None:
    """Run an agent job in the background.

    Args:
        job_id: Database job ID.
        agent_type: Type of agent to run.
        session_id: Session ID.
        input_data: Input data for the agent.
    """
    from app.agents.runner import AgentRunner
    from app.core.database import get_session_factory
    from app.services import job_service

    # Small delay to let the response return first
    await asyncio.sleep(0.1)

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

        except Exception as e:
            await job_service.update_job_status(
                db, job_id, JobStatus.FAILED, error_message=str(e)
            )
            await db.commit()


def enqueue_agent_job(
    background_tasks: Any,  # FastAPI BackgroundTasks
    job_id: str,
    agent_type: str,
    session_id: str,
    input_data: dict[str, Any],
) -> None:
    """Enqueue an agent job for background processing.

    Args:
        background_tasks: FastAPI BackgroundTasks instance.
        job_id: Database job ID.
        agent_type: Type of agent to run.
        session_id: Session ID.
        input_data: Input data for the agent.
    """
    background_tasks.add_task(
        run_agent_job_async,
        job_id=job_id,
        agent_type=agent_type,
        session_id=session_id,
        input_data=input_data,
    )
