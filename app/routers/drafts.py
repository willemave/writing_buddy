"""Draft management API endpoints."""

from fastapi import APIRouter, HTTPException

from app.core.database import DbSession
from app.models.schemas import DraftCreate, DraftResponse
from app.services import draft_service, session_service

router = APIRouter(prefix="/sessions/{session_id}/drafts", tags=["drafts"])


@router.post("", response_model=DraftResponse, status_code=201)
async def create_draft(
    db: DbSession,
    session_id: str,
    data: DraftCreate,
) -> DraftResponse:
    """Create a new draft for a session.

    Args:
        db: Database session.
        session_id: Session ID.
        data: Draft creation data.

    Returns:
        Created draft.

    Raises:
        HTTPException: If session not found.
    """
    # Verify session exists
    session = await session_service.get_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    draft = await draft_service.create_draft(db, session_id, data)
    return DraftResponse.model_validate(draft)


@router.get("", response_model=list[DraftResponse])
async def list_drafts(
    db: DbSession,
    session_id: str,
) -> list[DraftResponse]:
    """List all drafts for a session.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        List of drafts.

    Raises:
        HTTPException: If session not found.
    """
    session = await session_service.get_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    drafts = await draft_service.list_drafts(db, session_id)
    return [DraftResponse.model_validate(d) for d in drafts]


@router.get("/current", response_model=DraftResponse)
async def get_current_draft(
    db: DbSession,
    session_id: str,
) -> DraftResponse:
    """Get the current draft for a session.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        Current draft.

    Raises:
        HTTPException: If session or draft not found.
    """
    session = await session_service.get_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    draft = await draft_service.get_current_draft(db, session_id)
    if not draft:
        raise HTTPException(status_code=404, detail="No current draft found")

    return DraftResponse.model_validate(draft)


@router.get("/{draft_id}", response_model=DraftResponse)
async def get_draft(
    db: DbSession,
    session_id: str,
    draft_id: str,
) -> DraftResponse:
    """Get a specific draft.

    Args:
        db: Database session.
        session_id: Session ID.
        draft_id: Draft ID.

    Returns:
        Draft.

    Raises:
        HTTPException: If draft not found or doesn't belong to session.
    """
    draft = await draft_service.get_draft(db, draft_id)
    if not draft or draft.session_id != session_id:
        raise HTTPException(status_code=404, detail="Draft not found")

    return DraftResponse.model_validate(draft)


@router.post("/{draft_id}/set-current", response_model=DraftResponse)
async def set_current_draft(
    db: DbSession,
    session_id: str,
    draft_id: str,
) -> DraftResponse:
    """Set a draft as the current draft.

    Args:
        db: Database session.
        session_id: Session ID.
        draft_id: Draft ID.

    Returns:
        Updated draft.

    Raises:
        HTTPException: If draft not found.
    """
    draft = await draft_service.set_current_draft(db, session_id, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    return DraftResponse.model_validate(draft)
