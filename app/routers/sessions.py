"""Session management API endpoints."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.core.database import DbSession
from app.models.database import SessionStatus
from app.models.schemas import (
    SessionCreate,
    SessionDetailResponse,
    SessionListResponse,
    SessionResponse,
    SessionUpdate,
)
from app.services import session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse, status_code=201)
async def create_session(db: DbSession, data: SessionCreate) -> SessionResponse:
    """Create a new writing session.

    Args:
        db: Database session.
        data: Session creation data.

    Returns:
        Created session.
    """
    session = await session_service.create_session(db, data)
    return SessionResponse.model_validate(session)


@router.get("", response_model=SessionListResponse)
async def list_sessions(
    db: DbSession,
    status: Annotated[SessionStatus | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SessionListResponse:
    """List writing sessions.

    Args:
        db: Database session.
        status: Optional status filter.
        limit: Maximum results.
        offset: Pagination offset.

    Returns:
        List of sessions with total count.
    """
    sessions, total = await session_service.list_sessions(db, status, limit, offset)
    return SessionListResponse(
        sessions=[SessionResponse.model_validate(s) for s in sessions],
        total=total,
    )


@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(db: DbSession, session_id: str) -> SessionDetailResponse:
    """Get a session by ID with related data.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        Session with drafts and jobs.

    Raises:
        HTTPException: If session not found.
    """
    session = await session_service.get_session_with_relations(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionDetailResponse.model_validate(session)


@router.patch("/{session_id}", response_model=SessionResponse)
async def update_session(
    db: DbSession,
    session_id: str,
    data: SessionUpdate,
) -> SessionResponse:
    """Update a session.

    Args:
        db: Database session.
        session_id: Session ID.
        data: Update data.

    Returns:
        Updated session.

    Raises:
        HTTPException: If session not found.
    """
    session = await session_service.update_session(db, session_id, data)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionResponse.model_validate(session)


@router.delete("/{session_id}", status_code=204)
async def delete_session(db: DbSession, session_id: str) -> None:
    """Delete a session and all related data.

    Args:
        db: Database session.
        session_id: Session ID.

    Raises:
        HTTPException: If session not found.
    """
    deleted = await session_service.delete_session(db, session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
