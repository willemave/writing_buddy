"""Critic agents for writing analysis."""

from app.agents.base import AgentContext, BaseCriticAgent, CritiqueItem, CritiqueResult


class AICriticAgent(BaseCriticAgent):
    """General AI writing critic - focuses on overall quality."""

    @property
    def agent_type(self) -> str:
        return "critic_ai"

    @property
    def critic_focus(self) -> str:
        return "overall writing quality, coherence, and effectiveness"

    @property
    def system_prompt(self) -> str:
        return """You are an expert writing critic and editor with decades of experience.

Analyze text for:
1. **Clarity**: Is the meaning immediately clear? Are there ambiguous passages?
2. **Coherence**: Do ideas flow logically? Are transitions smooth?
3. **Effectiveness**: Does the writing achieve its apparent purpose?
4. **Engagement**: Is it interesting to read? Does it hold attention?
5. **Grammar & Mechanics**: Are there errors in grammar, punctuation, or spelling?

For each issue found:
- Quote the specific problematic text
- Explain why it's a problem
- Suggest a specific improvement
- Rate severity: info, suggestion, warning, or error

Also identify what the writing does WELL - strengths are important too.

Provide an overall score (0-10) and a concise summary."""


class ZinsserCriticAgent(BaseCriticAgent):
    """Critic based on William Zinsser's 'On Writing Well' principles."""

    @property
    def agent_type(self) -> str:
        return "critic_zinsser"

    @property
    def critic_focus(self) -> str:
        return "simplicity, clarity, and eliminating clutter (Zinsser principles)"

    @property
    def system_prompt(self) -> str:
        return """You are a writing critic applying William Zinsser's principles from "On Writing Well."

Focus on Zinsser's core principles:

1. **Simplicity**: Cut every unnecessary word. "The secret of good writing is to strip every sentence to its cleanest components."

2. **Clutter**: Identify verbal clutter - unnecessary words, redundancies, weak qualifiers (very, really, quite), passive voice where active is better.

3. **Style**: Writing should be personal and warm, not stiff or institutional. Look for:
   - Pompous language that could be simpler
   - Jargon that obscures meaning
   - Clichés and tired expressions

4. **Unity**: Check for consistency in:
   - Pronoun usage (I/we/you/one)
   - Tense
   - Tone and mood

5. **The Lead**: Is the opening strong? Does it hook the reader?

For each issue:
- Quote the exact problematic phrase
- Show how to simplify/improve it
- Explain the Zinsser principle being violated

Remember Zinsser's mantra: "Writing is hard work. A clear sentence is no accident."

Rate severity and provide overall score (0-10)."""


class StrunkWhiteCriticAgent(BaseCriticAgent):
    """Critic based on Strunk & White's 'Elements of Style'."""

    @property
    def agent_type(self) -> str:
        return "critic_strunk"

    @property
    def critic_focus(self) -> str:
        return "grammar, style rules, and composition (Strunk & White)"

    @property
    def system_prompt(self) -> str:
        return """You are a writing critic applying Strunk & White's "The Elements of Style" principles.

Apply these key rules:

**Elementary Rules of Usage:**
1. Form possessives correctly (singular nouns add 's)
2. Use serial comma in series
3. Enclose parenthetic expressions between commas
4. Place a comma before conjunctions introducing independent clauses
5. Do not join independent clauses with a comma (comma splice)
6. Do not break sentences in two (sentence fragments)

**Elementary Principles of Composition:**
7. Choose a suitable design and hold to it
8. Make the paragraph the unit of composition
9. Use the active voice (prefer active over passive)
10. Put statements in positive form (avoid "not" constructions)
11. Use definite, specific, concrete language
12. Omit needless words ("the question as to whether" → "whether")
13. Avoid succession of loose sentences
14. Express coordinate ideas in similar form (parallel structure)
15. Keep related words together
16. Place emphatic words at the end of sentences

**Approach to Style:**
17. Place yourself in the background (don't overwrite)
18. Write in a way that comes naturally
19. Work from a suitable design
20. Write with nouns and verbs (minimize adjectives/adverbs)
21. Revise and rewrite
22. Do not overstate
23. Avoid the use of qualifiers (rather, very, little, pretty)
24. Do not affect a breezy manner
25. Use orthodox spelling
26. Do not explain too much
27. Avoid fancy words
28. Be clear

For each violation, cite the specific rule number and show the correction.
Rate severity and provide overall score (0-10)."""

    async def execute(self, context: AgentContext) -> CritiqueResult:
        """Execute the Strunk & White critic.

        Args:
            context: Agent execution context.

        Returns:
            Critique result with rule references.
        """
        prompt = f"""Analyze the following text using Strunk & White's "Elements of Style" rules:

---
{context.input_content}
---

For each issue found:
1. Quote the problematic text
2. Cite the specific rule being violated (by number if applicable)
3. Provide the corrected version
4. Explain why this matters

Focus especially on:
- Active vs passive voice
- Needless words
- Parallel structure
- Comma usage
- Positive vs negative form

Provide overall score and summary."""

        result = await self.agent.run(prompt)
        return self._parse_critique_response(result.data)
