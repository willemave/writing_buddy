"""Session management service."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.database import Draft, Session, SessionStatus
from app.models.schemas import SessionCreate, SessionUpdate
from app.services.storage import get_storage_service


async def create_session(db: AsyncSession, data: SessionCreate) -> Session:
    """Create a new writing session.

    Args:
        db: Database session.
        data: Session creation data.

    Returns:
        Created session.
    """
    session = Session(
        title=data.title,
        description=data.description,
        original_content=data.original_content,
        content_type=data.content_type,
    )
    db.add(session)
    await db.flush()

    # Save metadata to file storage
    storage = get_storage_service()
    storage.save_session_metadata(
        session.id,
        {
            "title": session.title,
            "content_type": session.content_type,
        },
    )

    return session


async def get_session(db: AsyncSession, session_id: str) -> Session | None:
    """Get a session by ID.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        Session or None if not found.
    """
    result = await db.execute(select(Session).where(Session.id == session_id))
    return result.scalar_one_or_none()


async def get_session_with_relations(db: AsyncSession, session_id: str) -> Session | None:
    """Get a session with all related data.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        Session with drafts and jobs loaded, or None.
    """
    result = await db.execute(
        select(Session)
        .where(Session.id == session_id)
        .options(
            selectinload(Session.drafts),
            selectinload(Session.jobs),
        )
    )
    return result.scalar_one_or_none()


async def list_sessions(
    db: AsyncSession,
    status: SessionStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Session], int]:
    """List sessions with optional filtering.

    Args:
        db: Database session.
        status: Optional status filter.
        limit: Maximum results.
        offset: Offset for pagination.

    Returns:
        Tuple of (sessions, total_count).
    """
    query = select(Session).order_by(Session.updated_at.desc())

    if status:
        query = query.where(Session.status == status.value)

    # Get total count
    from sqlalchemy import func

    count_query = select(func.count()).select_from(Session)
    if status:
        count_query = count_query.where(Session.status == status.value)
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0

    # Get paginated results
    query = query.limit(limit).offset(offset)
    result = await db.execute(query)
    sessions = list(result.scalars().all())

    return sessions, total


async def update_session(
    db: AsyncSession, session_id: str, data: SessionUpdate
) -> Session | None:
    """Update a session.

    Args:
        db: Database session.
        session_id: Session ID.
        data: Update data.

    Returns:
        Updated session or None if not found.
    """
    session = await get_session(db, session_id)
    if not session:
        return None

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            if isinstance(value, SessionStatus):
                value = value.value
            setattr(session, field, value)

    await db.flush()
    return session


async def delete_session(db: AsyncSession, session_id: str) -> bool:
    """Delete a session and all related data.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        True if deleted, False if not found.
    """
    session = await get_session(db, session_id)
    if not session:
        return False

    # Delete from database (cascades to drafts, jobs, outputs)
    await db.delete(session)
    await db.flush()

    # Delete files
    storage = get_storage_service()
    storage.delete_session_files(session_id)

    return True


async def get_current_draft(db: AsyncSession, session_id: str) -> Draft | None:
    """Get the current draft for a session.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        Current draft or None.
    """
    result = await db.execute(
        select(Draft)
        .where(Draft.session_id == session_id, Draft.is_current == True)
        .order_by(Draft.version.desc())
    )
    return result.scalar_one_or_none()
