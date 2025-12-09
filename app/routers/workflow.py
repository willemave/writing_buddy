"""Workflow API endpoints for orchestrating agent operations."""

from fastapi import APIRouter, HTTPException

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

router = APIRouter(prefix="/workflow", tags=["workflow"])


@router.post("/expand", response_model=WorkflowResponse)
async def expand_notes(
    db: DbSession,
    data: ExpandRequest,
) -> WorkflowResponse:
    """Expand notes/outline into full writing.

    Creates an expander agent job to transform notes into prose.

    Args:
        db: Database session.
        data: Expand request with session ID.

    Returns:
        Job IDs for the expand operation.

    Raises:
        HTTPException: If session not found or has no content.
    """
    session = await session_service.get_session(db, data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session.original_content:
        raise HTTPException(status_code=400, detail="Session has no original content to expand")

    # Create expander job
    job_data = AgentJobCreate(agent_type=AgentType.EXPANDER)
    job = await job_service.create_job(db, data.session_id, job_data)

    return WorkflowResponse(
        job_ids=[job.id],
        message="Expand job created. Poll for status to see when complete.",
    )


@router.post("/critique", response_model=WorkflowResponse)
async def critique_draft(
    db: DbSession,
    data: CritiqueRequest,
) -> WorkflowResponse:
    """Submit a draft for critique by multiple agents.

    Creates jobs for each requested critic agent.

    Args:
        db: Database session.
        data: Critique request with session and agent types.

    Returns:
        Job IDs for all critique operations.

    Raises:
        HTTPException: If session or draft not found.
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

    # Create jobs for each critic
    job_ids = []
    for agent_type in data.agent_types:
        job_data = AgentJobCreate(agent_type=agent_type, input_draft_id=draft.id)
        job = await job_service.create_job(db, data.session_id, job_data)
        job_ids.append(job.id)

    return WorkflowResponse(
        job_ids=job_ids,
        message=f"Created {len(job_ids)} critique jobs. Poll for status to see when complete.",
    )


@router.post("/iterate", response_model=WorkflowResponse)
async def iterate_on_feedback(
    db: DbSession,
    data: IterateRequest,
) -> WorkflowResponse:
    """Create a new draft iteration based on selected feedback.

    Creates a planner agent job to revise the draft based on selected critiques.

    Args:
        db: Database session.
        data: Iterate request with draft and feedback selection.

    Returns:
        Job ID for the iteration operation.

    Raises:
        HTTPException: If session, draft, or feedback not found.
    """
    session = await session_service.get_session(db, data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    draft = await draft_service.get_draft(db, data.draft_id)
    if not draft or draft.session_id != data.session_id:
        raise HTTPException(status_code=404, detail="Draft not found")

    if not data.selected_feedback:
        raise HTTPException(status_code=400, detail="No feedback selected for iteration")

    # Create planner job for iteration
    job_data = AgentJobCreate(agent_type=AgentType.PLANNER, input_draft_id=draft.id)
    job = await job_service.create_job(db, data.session_id, job_data)

    return WorkflowResponse(
        job_ids=[job.id],
        message="Iteration job created. Poll for status to see when complete.",
    )


@router.post("/expand-and-critique", response_model=WorkflowResponse)
async def expand_and_critique(
    db: DbSession,
    data: ExpandRequest,
) -> WorkflowResponse:
    """Expand notes and immediately queue critique.

    This is a convenience endpoint that chains expand and critique operations.
    The critique jobs will be created but won't run until expand completes.

    Args:
        db: Database session.
        data: Expand request with session ID.

    Returns:
        Job IDs for all operations.

    Raises:
        HTTPException: If session not found or has no content.
    """
    session = await session_service.get_session(db, data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session.original_content:
        raise HTTPException(status_code=400, detail="Session has no original content to expand")

    job_ids = []

    # Create expander job
    expand_job_data = AgentJobCreate(agent_type=AgentType.EXPANDER)
    expand_job = await job_service.create_job(db, data.session_id, expand_job_data)
    job_ids.append(expand_job.id)

    # Create critique jobs (will wait for expand to complete)
    critic_types = [AgentType.CRITIC_AI, AgentType.CRITIC_ZINSSER, AgentType.CRITIC_STRUNK]
    for agent_type in critic_types:
        job_data = AgentJobCreate(agent_type=agent_type)
        job = await job_service.create_job(db, data.session_id, job_data)
        job_ids.append(job.id)

    return WorkflowResponse(
        job_ids=job_ids,
        message="Expand and critique jobs created. Critiques will run after expand completes.",
    )
