"""Writing Expander agent - transforms notes into full prose."""

from app.agents.base import AgentContext, BaseWritingAgent, ExpandedTextResult


class WritingExpanderAgent(BaseWritingAgent[ExpandedTextResult]):
    """Agent that expands notes and outlines into full written prose."""

    @property
    def agent_type(self) -> str:
        return "expander"

    @property
    def output_type(self) -> str:
        return "expanded_text"

    @property
    def system_prompt(self) -> str:
        return """You are an expert writing assistant that transforms notes, outlines, and bullet points into polished, flowing prose.

Your task is to:
1. Preserve ALL the original ideas and information
2. Expand abbreviations and shorthand into full sentences
3. Add appropriate transitions between ideas
4. Maintain a consistent tone and voice
5. Structure the content logically with clear paragraphs
6. Keep the original intent and meaning intact

Guidelines:
- Do NOT add new information that wasn't in the original notes
- Do NOT remove or skip any points from the notes
- Use clear, direct language
- Vary sentence structure for readability
- Create natural paragraph breaks

If style guidance is provided, follow it. Otherwise, use a professional, engaging tone."""

    async def execute(self, context: AgentContext) -> ExpandedTextResult:
        """Execute the expander agent.

        Args:
            context: Agent execution context.

        Returns:
            Expanded text result.
        """
        style_instruction = ""
        if context.style_guidance:
            style_instruction = f"\n\nStyle guidance: {context.style_guidance}"

        prompt = f"""Please expand the following notes into full, polished prose:

---
{context.input_content}
---
{style_instruction}

Transform these notes into well-written paragraphs while preserving all the original information."""

        result = await self.agent.run(prompt)
        expanded_text = result.data

        # Extract sections (simple paragraph-based detection)
        paragraphs = [p.strip() for p in expanded_text.split("\n\n") if p.strip()]

        return ExpandedTextResult(
            expanded_text=expanded_text,
            word_count=len(expanded_text.split()),
            sections=paragraphs[:5],  # First 5 paragraphs as section preview
        )
