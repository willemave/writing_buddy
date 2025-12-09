"""Tests for session service."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import SessionStatus
from app.models.schemas import SessionCreate, SessionUpdate
from app.services import session_service


@pytest.mark.asyncio
class TestSessionService:
    """Tests for session service functions."""

    async def test_create_session(self, db_session: AsyncSession):
        """Test creating a session."""
        data = SessionCreate(
            title="Test Session",
            description="Test description",
            original_content="Test content",
            content_type="notes",
        )

        session = await session_service.create_session(db_session, data)
        await db_session.commit()

        assert session.id is not None
        assert session.title == "Test Session"
        assert session.description == "Test description"
        assert session.original_content == "Test content"
        assert session.content_type == "notes"
        assert session.status == SessionStatus.ACTIVE.value

    async def test_get_session(self, db_session: AsyncSession):
        """Test getting a session by ID."""
        # Create a session
        data = SessionCreate(title="Get Test")
        created = await session_service.create_session(db_session, data)
        await db_session.commit()

        # Get the session
        session = await session_service.get_session(db_session, created.id)

        assert session is not None
        assert session.id == created.id
        assert session.title == "Get Test"

    async def test_get_session_not_found(self, db_session: AsyncSession):
        """Test getting a non-existent session."""
        session = await session_service.get_session(db_session, "non-existent")

        assert session is None

    async def test_list_sessions(self, db_session: AsyncSession):
        """Test listing sessions."""
        # Create multiple sessions
        for i in range(5):
            data = SessionCreate(title=f"List Test {i}")
            await session_service.create_session(db_session, data)
        await db_session.commit()

        # List sessions
        sessions, total = await session_service.list_sessions(db_session)

        assert total >= 5
        assert len(sessions) >= 5

    async def test_list_sessions_with_filter(self, db_session: AsyncSession):
        """Test listing sessions with status filter."""
        # Create active and archived sessions
        active_data = SessionCreate(title="Active Session")
        active = await session_service.create_session(db_session, active_data)

        archived_data = SessionCreate(title="Archived Session")
        archived = await session_service.create_session(db_session, archived_data)
        archived.status = SessionStatus.ARCHIVED.value

        await db_session.commit()

        # List only active
        sessions, _ = await session_service.list_sessions(
            db_session, status=SessionStatus.ACTIVE
        )

        active_ids = [s.id for s in sessions]
        assert active.id in active_ids

    async def test_update_session(self, db_session: AsyncSession):
        """Test updating a session."""
        # Create a session
        data = SessionCreate(title="Original Title")
        session = await session_service.create_session(db_session, data)
        await db_session.commit()

        # Update the session
        update_data = SessionUpdate(title="Updated Title", description="New desc")
        updated = await session_service.update_session(
            db_session, session.id, update_data
        )
        await db_session.commit()

        assert updated is not None
        assert updated.title == "Updated Title"
        assert updated.description == "New desc"

    async def test_delete_session(self, db_session: AsyncSession):
        """Test deleting a session."""
        # Create a session
        data = SessionCreate(title="To Delete")
        session = await session_service.create_session(db_session, data)
        await db_session.commit()

        # Delete the session
        result = await session_service.delete_session(db_session, session.id)
        await db_session.commit()

        assert result is True

        # Verify it's gone
        deleted = await session_service.get_session(db_session, session.id)
        assert deleted is None

    async def test_delete_session_not_found(self, db_session: AsyncSession):
        """Test deleting a non-existent session."""
        result = await session_service.delete_session(db_session, "non-existent")

        assert result is False
