"""Planning Agent - orchestrates iterations and feedback incorporation."""

from app.agents.base import AgentContext, BaseWritingAgent, IterationResult


class PlanningAgent(BaseWritingAgent[IterationResult]):
    """Agent that plans and executes writing iterations based on feedback."""

    @property
    def agent_type(self) -> str:
        return "planner"

    @property
    def output_type(self) -> str:
        return "iteration"

    @property
    def system_prompt(self) -> str:
        return """You are an expert writing editor who revises text based on specific feedback.

Your task is to:
1. Carefully analyze the provided feedback items
2. Plan which changes to make and in what order
3. Revise the text to address the feedback
4. Maintain the original voice and intent while improving quality

Guidelines:
- Address ONLY the specific feedback provided
- Don't make changes unrelated to the feedback
- Preserve content that wasn't flagged
- Make minimal changes to achieve the improvement
- Ensure changes don't introduce new problems

After revision:
- List each change made
- Note which feedback items were addressed
- If any feedback couldn't be addressed, explain why"""

    async def execute(self, context: AgentContext) -> IterationResult:
        """Execute the planning agent to revise text.

        Args:
            context: Agent execution context with selected feedback.

        Returns:
            Iteration result with revised text.
        """
        feedback_text = ""
        if context.selected_feedback:
            feedback_text = "\n".join(f"- {fb}" for fb in context.selected_feedback)
        else:
            feedback_text = "No specific feedback provided. Make general improvements."

        prompt = f"""Please revise the following text based on the feedback provided:

ORIGINAL TEXT:
---
{context.input_content}
---

FEEDBACK TO ADDRESS:
{feedback_text}

---

Instructions:
1. Read the original text carefully
2. Review each feedback item
3. Plan your revisions
4. Revise the text, addressing each feedback item
5. After the revised text, list:
   - Changes made (bullet points)
   - Which feedback items were addressed

Provide the REVISED TEXT first, then the change summary."""

        result = await self.agent.run(prompt)
        response_text = result.data

        # Parse the response to extract revised text and changes
        revised_text, changes_made, feedback_addressed = self._parse_revision_response(
            response_text, context.selected_feedback or []
        )

        return IterationResult(
            revised_text=revised_text,
            changes_made=changes_made,
            feedback_addressed=feedback_addressed,
        )

    def _parse_revision_response(
        self,
        response: str,
        selected_feedback: list[str],
    ) -> tuple[list[str], list[str], list[str]]:
        """Parse the LLM response to extract components.

        Args:
            response: Raw LLM response.
            selected_feedback: Original feedback items.

        Returns:
            Tuple of (revised_text, changes_made, feedback_addressed).
        """
        # Simple parsing - look for common section markers
        revised_text = response
        changes_made = []
        feedback_addressed = selected_feedback.copy()

        # Try to split on common markers
        markers = ["changes made:", "revisions:", "modifications:", "summary:"]
        lower_response = response.lower()

        for marker in markers:
            if marker in lower_response:
                idx = lower_response.index(marker)
                revised_text = response[:idx].strip()
                changes_section = response[idx:].strip()

                # Extract bullet points as changes
                lines = changes_section.split("\n")
                for line in lines:
                    line = line.strip()
                    if line.startswith("-") or line.startswith("•") or line.startswith("*"):
                        changes_made.append(line.lstrip("-•* "))

                break

        # Clean up revised text (remove markdown code blocks if present)
        if revised_text.startswith("```"):
            lines = revised_text.split("\n")
            revised_text = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])

        return revised_text, changes_made, feedback_addressed
