"""Base agent infrastructure using pydantic-ai."""

import json
from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel

from app.core.settings import get_settings
from app.models.schemas import CritiqueItem, CritiqueResult

# Type variable for agent output
T = TypeVar("T", bound=BaseModel)


class AgentContext(BaseModel):
    """Context passed to all agents."""

    session_id: str
    job_id: str
    input_content: str
    style_guidance: str | None = None
    selected_feedback: list[str] | None = None


class BaseWritingAgent(ABC, Generic[T]):
    """Base class for all writing agents.

    Provides common functionality for agent setup, execution, and output handling.
    """

    def __init__(self):
        """Initialize the agent."""
        self.settings = get_settings()
        self._agent: Agent | None = None

    @property
    @abstractmethod
    def agent_type(self) -> str:
        """Return the agent type identifier."""
        pass

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for the agent."""
        pass

    @property
    def output_type(self) -> str:
        """Return the output type for storage."""
        return "text"

    def _get_model(self) -> OpenAIModel:
        """Get the AI model to use."""
        return OpenAIModel(
            self.settings.default_model,
            api_key=self.settings.openai_api_key,
        )

    def _create_agent(self) -> Agent:
        """Create and configure the pydantic-ai agent."""
        return Agent(
            model=self._get_model(),
            system_prompt=self.system_prompt,
        )

    @property
    def agent(self) -> Agent:
        """Get or create the agent instance."""
        if self._agent is None:
            self._agent = self._create_agent()
        return self._agent

    @abstractmethod
    async def execute(self, context: AgentContext) -> T:
        """Execute the agent with the given context.

        Args:
            context: Agent execution context.

        Returns:
            Agent output of type T.
        """
        pass

    async def run(
        self,
        session_id: str,
        job_id: str,
        input_content: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Run the agent and return results.

        Args:
            session_id: Session ID.
            job_id: Job ID.
            input_content: Input content to process.
            **kwargs: Additional context parameters.

        Returns:
            Dict with output_type, content, and metadata.
        """
        context = AgentContext(
            session_id=session_id,
            job_id=job_id,
            input_content=input_content,
            **kwargs,
        )

        result = await self.execute(context)

        return {
            "output_type": self.output_type,
            "content": self._serialize_output(result),
            "metadata": self._get_metadata(result),
        }

    def _serialize_output(self, result: T) -> str:
        """Serialize the output for storage.

        Args:
            result: Agent output.

        Returns:
            JSON string representation.
        """
        if isinstance(result, BaseModel):
            return result.model_dump_json()
        return json.dumps(result)

    def _get_metadata(self, result: T) -> dict[str, Any]:
        """Extract metadata from the result.

        Args:
            result: Agent output.

        Returns:
            Metadata dictionary.
        """
        return {"agent_type": self.agent_type}


class BaseCriticAgent(BaseWritingAgent[CritiqueResult]):
    """Base class for critic agents."""

    @property
    def output_type(self) -> str:
        return "critique"

    @property
    @abstractmethod
    def critic_focus(self) -> str:
        """Return the focus area for this critic."""
        pass

    @property
    def system_prompt(self) -> str:
        return f"""You are an expert writing critic focused on {self.critic_focus}.

Analyze the provided text and provide detailed, actionable feedback.

Your critique should:
1. Identify specific issues with exact text references
2. Provide clear, constructive suggestions
3. Explain WHY each suggestion matters
4. Rate severity: info (minor polish), suggestion (would improve), warning (should fix), error (must fix)

Also provide:
- An overall score from 0-10
- A brief summary of key findings
- List of strengths in the writing

Return your analysis in a structured format."""

    async def execute(self, context: AgentContext) -> CritiqueResult:
        """Execute the critic agent.

        Args:
            context: Agent execution context.

        Returns:
            Critique result.
        """
        prompt = f"""Please analyze the following text:

---
{context.input_content}
---

Provide your critique focusing on {self.critic_focus}."""

        result = await self.agent.run(prompt)

        # Parse the response into structured format
        return self._parse_critique_response(result.data)

    def _parse_critique_response(self, response: str) -> CritiqueResult:
        """Parse LLM response into CritiqueResult.

        This is a simplified parser - in production, you'd use
        structured output from the LLM.

        Args:
            response: Raw LLM response.

        Returns:
            Structured critique result.
        """
        # Default fallback - in practice, use structured output
        return CritiqueResult(
            overall_score=7.0,
            summary=response[:500] if len(response) > 500 else response,
            items=[
                CritiqueItem(
                    category=self.critic_focus,
                    severity="suggestion",
                    suggestion="See detailed analysis",
                    explanation=response,
                )
            ],
            strengths=["Analysis completed"],
        )


class ExpandedTextResult(BaseModel):
    """Result from the expander agent."""

    expanded_text: str
    word_count: int
    sections: list[str] = []


class IterationResult(BaseModel):
    """Result from the iteration/planner agent."""

    revised_text: str
    changes_made: list[str]
    feedback_addressed: list[str]
