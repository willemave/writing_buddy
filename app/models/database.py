"""SQLAlchemy database models."""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

if TYPE_CHECKING:
    pass


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid4())


class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


class SessionStatus(str, Enum):
    """Status of a writing session."""

    ACTIVE = "active"
    ARCHIVED = "archived"


class JobStatus(str, Enum):
    """Status of an agent job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentType(str, Enum):
    """Types of AI agents."""

    EXPANDER = "expander"
    CRITIC_AI = "critic_ai"
    CRITIC_ZINSSER = "critic_zinsser"
    CRITIC_STRUNK = "critic_strunk"
    PLANNER = "planner"


class Session(Base):
    """Writing session containing drafts and agent outputs."""

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=SessionStatus.ACTIVE.value)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Original input (notes/outline or existing writing)
    original_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_type: Mapped[str] = mapped_column(
        String(20), default="notes"
    )  # "notes" or "existing"

    # Relationships
    drafts: Mapped[list["Draft"]] = relationship(
        "Draft", back_populates="session", cascade="all, delete-orphan"
    )
    jobs: Mapped[list["AgentJob"]] = relationship(
        "AgentJob", back_populates="session", cascade="all, delete-orphan"
    )


class Draft(Base):
    """A draft version of writing within a session."""

    __tablename__ = "drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(default=1)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_current: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Source tracking
    source_type: Mapped[str] = mapped_column(
        String(20), default="user"
    )  # "user", "expander", "iteration"
    source_job_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("agent_jobs.id", ondelete="SET NULL"), nullable=True
    )

    # Relationships
    session: Mapped["Session"] = relationship("Session", back_populates="drafts")
    source_job: Mapped["AgentJob | None"] = relationship(
        "AgentJob", foreign_keys=[source_job_id]
    )


class AgentJob(Base):
    """A job representing an agent operation."""

    __tablename__ = "agent_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    agent_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=JobStatus.PENDING.value)

    # Input reference
    input_draft_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("drafts.id", ondelete="SET NULL"), nullable=True
    )

    # Timing
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Error tracking
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(default=0)

    # Relationships
    session: Mapped["Session"] = relationship("Session", back_populates="jobs")
    input_draft: Mapped["Draft | None"] = relationship("Draft", foreign_keys=[input_draft_id])
    outputs: Mapped[list["AgentOutput"]] = relationship(
        "AgentOutput", back_populates="job", cascade="all, delete-orphan"
    )


class AgentOutput(Base):
    """Output from an agent job (critique, expanded text, etc.)."""

    __tablename__ = "agent_outputs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agent_jobs.id", ondelete="CASCADE"), nullable=False
    )
    output_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # "critique", "expanded_text", "plan"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Structured feedback (JSON stored as text for SQLite compatibility)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    job: Mapped["AgentJob"] = relationship("AgentJob", back_populates="outputs")
