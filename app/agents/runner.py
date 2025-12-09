"""Agent runner - executes agents by type."""

from typing import Any

from app.agents.base import BaseWritingAgent
from app.agents.critics import AICriticAgent, StrunkWhiteCriticAgent, ZinsserCriticAgent
from app.agents.expander import WritingExpanderAgent
from app.agents.planner import PlanningAgent
from app.core.database import get_session_factory
from app.services import draft_service, session_service


class AgentRunner:
    """Runs agents based on type and manages input/output."""

    # Agent type to class mapping
    AGENT_CLASSES: dict[str, type[BaseWritingAgent]] = {
        "expander": WritingExpanderAgent,
        "critic_ai": AICriticAgent,
        "critic_zinsser": ZinsserCriticAgent,
        "critic_strunk": StrunkWhiteCriticAgent,
        "planner": PlanningAgent,
    }

    def __init__(self):
        """Initialize the agent runner."""
        self._agents: dict[str, BaseWritingAgent] = {}

    def get_agent(self, agent_type: str) -> BaseWritingAgent:
        """Get or create an agent instance.

        Args:
            agent_type: Type of agent.

        Returns:
            Agent instance.

        Raises:
            ValueError: If agent type is unknown.
        """
        if agent_type not in self.AGENT_CLASSES:
            raise ValueError(f"Unknown agent type: {agent_type}")

        if agent_type not in self._agents:
            self._agents[agent_type] = self.AGENT_CLASSES[agent_type]()

        return self._agents[agent_type]

    async def run(
        self,
        agent_type: str,
        session_id: str,
        job_id: str,
        input_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Run an agent job.

        Args:
            agent_type: Type of agent to run.
            session_id: Session ID.
            job_id: Job ID.
            input_data: Input data for the agent.

        Returns:
            Agent output with type, content, and metadata.
        """
        agent = self.get_agent(agent_type)

        # Get input content
        input_content = await self._get_input_content(
            session_id, input_data.get("draft_id")
        )

        # Run the agent
        result = await agent.run(
            session_id=session_id,
            job_id=job_id,
            input_content=input_content,
            style_guidance=input_data.get("style_guidance"),
            selected_feedback=input_data.get("selected_feedback"),
        )

        # For expander agent, also create a new draft
        if agent_type == "expander" and "expanded_text" in str(result.get("content", "")):
            await self._create_draft_from_expansion(session_id, job_id, result)

        return result

    async def _get_input_content(
        self,
        session_id: str,
        draft_id: str | None,
    ) -> str:
        """Get input content for an agent.

        Args:
            session_id: Session ID.
            draft_id: Optional specific draft ID.

        Returns:
            Content string.

        Raises:
            ValueError: If no content found.
        """
        session_factory = get_session_factory()

        async with session_factory() as db:
            if draft_id:
                draft = await draft_service.get_draft(db, draft_id)
                if draft:
                    return draft.content

            # Try current draft
            draft = await draft_service.get_current_draft(db, session_id)
            if draft:
                return draft.content

            # Fall back to session's original content
            session = await session_service.get_session(db, session_id)
            if session and session.original_content:
                return session.original_content

        raise ValueError(f"No input content found for session {session_id}")

    async def _create_draft_from_expansion(
        self,
        session_id: str,
        job_id: str,
        result: dict[str, Any],
    ) -> None:
        """Create a new draft from expander output.

        Args:
            session_id: Session ID.
            job_id: Job ID that created the draft.
            result: Agent result containing expanded text.
        """
        import json

        from app.models.schemas import DraftCreate

        try:
            content_data = json.loads(result["content"])
            expanded_text = content_data.get("expanded_text", "")

            if expanded_text:
                session_factory = get_session_factory()
                async with session_factory() as db:
                    draft_data = DraftCreate(content=expanded_text, source_type="expander")
                    await draft_service.create_draft(
                        db, session_id, draft_data, source_job_id=job_id
                    )
                    await db.commit()
        except (json.JSONDecodeError, KeyError):
            pass  # Silently skip if parsing fails
