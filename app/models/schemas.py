"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.database import AgentType, JobStatus, SessionStatus


# === Session Schemas ===


class SessionCreate(BaseModel):
    """Schema for creating a new session."""

    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    original_content: str | None = None
    content_type: str = Field(default="notes", pattern="^(notes|existing)$")


class SessionUpdate(BaseModel):
    """Schema for updating a session."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    status: SessionStatus | None = None


class SessionResponse(BaseModel):
    """Schema for session response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str | None
    status: str
    original_content: str | None
    content_type: str
    created_at: datetime
    updated_at: datetime


class SessionListResponse(BaseModel):
    """Schema for listing sessions."""

    sessions: list[SessionResponse]
    total: int


class SessionDetailResponse(SessionResponse):
    """Schema for detailed session response with related data."""

    drafts: list["DraftResponse"] = []
    jobs: list["AgentJobResponse"] = []


# === Draft Schemas ===


class DraftCreate(BaseModel):
    """Schema for creating a new draft."""

    content: str = Field(..., min_length=1)
    source_type: str = Field(default="user", pattern="^(user|expander|iteration)$")


class DraftResponse(BaseModel):
    """Schema for draft response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    version: int
    content: str
    is_current: bool
    source_type: str
    source_job_id: str | None
    created_at: datetime


# === Agent Job Schemas ===


class AgentJobCreate(BaseModel):
    """Schema for creating an agent job."""

    agent_type: AgentType
    input_draft_id: str | None = None


class AgentJobResponse(BaseModel):
    """Schema for agent job response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    agent_type: str
    status: str
    input_draft_id: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
    retry_count: int


class AgentJobDetailResponse(AgentJobResponse):
    """Schema for detailed agent job response with outputs."""

    outputs: list["AgentOutputResponse"] = []


# === Agent Output Schemas ===


class AgentOutputResponse(BaseModel):
    """Schema for agent output response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: str
    output_type: str
    content: str
    metadata_json: str | None
    created_at: datetime


# === Critique Schemas ===


class CritiqueItem(BaseModel):
    """A single critique point."""

    category: str  # e.g., "clarity", "conciseness", "structure"
    severity: str = Field(pattern="^(info|suggestion|warning|error)$")
    original_text: str | None = None
    suggestion: str
    explanation: str


class CritiqueResult(BaseModel):
    """Complete critique result from an agent."""

    overall_score: float = Field(ge=0, le=10)
    summary: str
    items: list[CritiqueItem]
    strengths: list[str] = []


# === Workflow Schemas ===


class ExpandRequest(BaseModel):
    """Request to expand notes into full writing."""

    session_id: str
    style_guidance: str | None = None


class CritiqueRequest(BaseModel):
    """Request to critique a draft."""

    session_id: str
    draft_id: str | None = None  # If None, uses current draft
    agent_types: list[AgentType] = Field(
        default=[AgentType.CRITIC_AI, AgentType.CRITIC_ZINSSER, AgentType.CRITIC_STRUNK]
    )


class IterateRequest(BaseModel):
    """Request to iterate on a draft based on feedback."""

    session_id: str
    draft_id: str
    selected_feedback: list[str]  # IDs of critique items to address


class WorkflowResponse(BaseModel):
    """Response for workflow operations."""

    job_ids: list[str]
    message: str


# === Health/Status Schemas ===


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    environment: str


class JobStatusResponse(BaseModel):
    """Response for checking job status."""

    jobs: list[AgentJobResponse]
    all_completed: bool
    has_errors: bool


# Forward references for nested models
SessionDetailResponse.model_rebuild()
AgentJobDetailResponse.model_rebuild()
