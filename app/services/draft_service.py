"""Draft management service."""

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Draft
from app.models.schemas import DraftCreate
from app.services.storage import get_storage_service


async def create_draft(
    db: AsyncSession,
    session_id: str,
    data: DraftCreate,
    source_job_id: str | None = None,
) -> Draft:
    """Create a new draft for a session.

    Args:
        db: Database session.
        session_id: Session ID.
        data: Draft creation data.
        source_job_id: Optional job ID that created this draft.

    Returns:
        Created draft.
    """
    # Get the next version number
    result = await db.execute(
        select(Draft.version)
        .where(Draft.session_id == session_id)
        .order_by(Draft.version.desc())
        .limit(1)
    )
    last_version = result.scalar() or 0
    next_version = last_version + 1

    # Mark all existing drafts as not current
    await db.execute(
        update(Draft).where(Draft.session_id == session_id).values(is_current=False)
    )

    # Create new draft
    draft = Draft(
        session_id=session_id,
        version=next_version,
        content=data.content,
        is_current=True,
        source_type=data.source_type,
        source_job_id=source_job_id,
    )
    db.add(draft)
    await db.flush()

    # Save to file storage
    storage = get_storage_service()
    storage.save_draft(session_id, draft.id, data.content)

    return draft


async def get_draft(db: AsyncSession, draft_id: str) -> Draft | None:
    """Get a draft by ID.

    Args:
        db: Database session.
        draft_id: Draft ID.

    Returns:
        Draft or None if not found.
    """
    result = await db.execute(select(Draft).where(Draft.id == draft_id))
    return result.scalar_one_or_none()


async def list_drafts(
    db: AsyncSession,
    session_id: str,
    limit: int = 50,
) -> list[Draft]:
    """List all drafts for a session.

    Args:
        db: Database session.
        session_id: Session ID.
        limit: Maximum results.

    Returns:
        List of drafts ordered by version.
    """
    result = await db.execute(
        select(Draft)
        .where(Draft.session_id == session_id)
        .order_by(Draft.version.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_current_draft(db: AsyncSession, session_id: str) -> Draft | None:
    """Get the current draft for a session.

    Args:
        db: Database session.
        session_id: Session ID.

    Returns:
        Current draft or None.
    """
    result = await db.execute(
        select(Draft).where(Draft.session_id == session_id, Draft.is_current == True)
    )
    return result.scalar_one_or_none()


async def set_current_draft(db: AsyncSession, session_id: str, draft_id: str) -> Draft | None:
    """Set a specific draft as the current draft.

    Args:
        db: Database session.
        session_id: Session ID.
        draft_id: Draft ID to set as current.

    Returns:
        The draft set as current, or None if not found.
    """
    # Verify draft exists and belongs to session
    draft = await get_draft(db, draft_id)
    if not draft or draft.session_id != session_id:
        return None

    # Mark all drafts as not current
    await db.execute(
        update(Draft).where(Draft.session_id == session_id).values(is_current=False)
    )

    # Mark target draft as current
    draft.is_current = True
    await db.flush()

    return draft


async def update_draft_content(db: AsyncSession, draft_id: str, content: str) -> Draft | None:
    """Update draft content (creates new version internally).

    Args:
        db: Database session.
        draft_id: Draft ID.
        content: New content.

    Returns:
        Updated draft or None if not found.
    """
    draft = await get_draft(db, draft_id)
    if not draft:
        return None

    # Update content
    draft.content = content
    await db.flush()

    # Update file storage
    storage = get_storage_service()
    storage.save_draft(draft.session_id, draft.id, content)

    return draft
