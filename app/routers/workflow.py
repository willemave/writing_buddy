"""Workflow API endpoints for orchestrating agent operations."""

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.core.database import DbSession
from app.models.database import AgentType
from app.models.schemas import (
    AgentJobCreate,
    CritiqueRequest,
    ExpandRequest,
    IterateRequest,
    WorkflowResponse,
)
from app.services import draft_service, job_service, session_service
from app.services.queue import enqueue_agent_job

router = APIRouter(prefix="/workflow", tags=["workflow"])


@router.post("/expand", response_model=WorkflowResponse)
async def expand_notes(
    db: DbSession,
    background_tasks: BackgroundTasks,
    data: ExpandRequest,
) -> WorkflowResponse:
    """Expand notes/outline into full writing.

    Args:
        db: Database session.
        background_tasks: FastAPI background tasks.
        data: Expand request with session ID.

    Returns:
        Job IDs for the expand operation.
    """
    session = await session_service.get_session(db, data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session.original_content:
        raise HTTPException(status_code=400, detail="Session has no original content to expand")

    # Create and enqueue expander job
    job_data = AgentJobCreate(agent_type=AgentType.EXPANDER)
    job = await job_service.create_job(db, data.session_id, job_data)

    enqueue_agent_job(
        background_tasks,
        job_id=job.id,
        agent_type=job.agent_type,
        session_id=data.session_id,
        input_data={"style_guidance": data.style_guidance},
    )

    return WorkflowResponse(
        job_ids=[job.id],
        message="Expand job started. Poll for status to see when complete.",
    )


@router.post("/critique", response_model=WorkflowResponse)
async def critique_draft(
    db: DbSession,
    background_tasks: BackgroundTasks,
    data: CritiqueRequest,
) -> WorkflowResponse:
    """Submit a draft for critique by multiple agents.

    Args:
        db: Database session.
        background_tasks: FastAPI background tasks.
        data: Critique request with session and agent types.

    Returns:
        Job IDs for all critique operations.
    """
    session = await session_service.get_session(db, data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get draft to critique
    if data.draft_id:
        draft = await draft_service.get_draft(db, data.draft_id)
        if not draft or draft.session_id != data.session_id:
            raise HTTPException(status_code=404, detail="Draft not found")
    else:
        draft = await draft_service.get_current_draft(db, data.session_id)
        if not draft:
            raise HTTPException(status_code=404, detail="No current draft to critique")

    # Create and enqueue jobs for each critic
    job_ids = []
    for agent_type in data.agent_types:
        job_data = AgentJobCreate(agent_type=agent_type, input_draft_id=draft.id)
        job = await job_service.create_job(db, data.session_id, job_data)
        job_ids.append(job.id)

        enqueue_agent_job(
            background_tasks,
            job_id=job.id,
            agent_type=job.agent_type,
            session_id=data.session_id,
            input_data={"draft_id": draft.id},
        )

    return WorkflowResponse(
        job_ids=job_ids,
        message=f"Created {len(job_ids)} critique jobs. Poll for status to see when complete.",
    )


@router.post("/iterate", response_model=WorkflowResponse)
async def iterate_on_feedback(
    db: DbSession,
    background_tasks: BackgroundTasks,
    data: IterateRequest,
) -> WorkflowResponse:
    """Create a new draft iteration based on selected feedback.

    Args:
        db: Database session.
        background_tasks: FastAPI background tasks.
        data: Iterate request with draft and feedback selection.

    Returns:
        Job ID for the iteration operation.
    """
    session = await session_service.get_session(db, data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    draft = await draft_service.get_draft(db, data.draft_id)
    if not draft or draft.session_id != data.session_id:
        raise HTTPException(status_code=404, detail="Draft not found")

    if not data.selected_feedback:
        raise HTTPException(status_code=400, detail="No feedback selected for iteration")

    # Create and enqueue planner job
    job_data = AgentJobCreate(agent_type=AgentType.PLANNER, input_draft_id=draft.id)
    job = await job_service.create_job(db, data.session_id, job_data)

    enqueue_agent_job(
        background_tasks,
        job_id=job.id,
        agent_type=job.agent_type,
        session_id=data.session_id,
        input_data={"draft_id": draft.id, "selected_feedback": data.selected_feedback},
    )

    return WorkflowResponse(
        job_ids=[job.id],
        message="Iteration job started. Poll for status to see when complete.",
    )


@router.post("/expand-and-critique", response_model=WorkflowResponse)
async def expand_and_critique(
    db: DbSession,
    background_tasks: BackgroundTasks,
    data: ExpandRequest,
) -> WorkflowResponse:
    """Expand notes and immediately queue critique.

    Note: Critiques start immediately but will use the expanded draft
    once it's created by the expander.

    Args:
        db: Database session.
        background_tasks: FastAPI background tasks.
        data: Expand request with session ID.

    Returns:
        Job IDs for all operations.
    """
    session = await session_service.get_session(db, data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session.original_content:
        raise HTTPException(status_code=400, detail="Session has no original content to expand")

    job_ids = []

    # Create and enqueue expander job
    expand_job_data = AgentJobCreate(agent_type=AgentType.EXPANDER)
    expand_job = await job_service.create_job(db, data.session_id, expand_job_data)
    job_ids.append(expand_job.id)

    enqueue_agent_job(
        background_tasks,
        job_id=expand_job.id,
        agent_type=expand_job.agent_type,
        session_id=data.session_id,
        input_data={"style_guidance": data.style_guidance},
    )

    # Create critique jobs (they'll pick up the expanded draft)
    critic_types = [AgentType.CRITIC_AI, AgentType.CRITIC_ZINSSER, AgentType.CRITIC_STRUNK]
    for agent_type in critic_types:
        job_data = AgentJobCreate(agent_type=agent_type)
        job = await job_service.create_job(db, data.session_id, job_data)
        job_ids.append(job.id)

        enqueue_agent_job(
            background_tasks,
            job_id=job.id,
            agent_type=job.agent_type,
            session_id=data.session_id,
            input_data={},
        )

    return WorkflowResponse(
        job_ids=job_ids,
        message="Expand and critique jobs started.",
    )
