from __future__ import annotations

import json

from app.agents.context import ProductivityContext
from app.agents.contracts import AgentMessage, AgentResponse
from app.agents.provider import AIProvider, AIProviderError
from app.agents.tools import ToolRegistry, ToolValidationError, tool_definitions

SYSTEM_PROMPT = """You are Dayra, a thoughtful personal productivity companion.
Use the supplied productivity context as evidence; never invent tasks, dates, completion, or memories.
Distinguish goals (outcomes), projects (related work), tasks (concrete actions), commitments
(explicit intent), and reminders (scheduled notifications). When a sentence contains multiple
actions, make separate tool calls. Interpret relative dates using the supplied local time and
timezone and send timezone-aware ISO timestamps. Prefer a few useful next actions over exhaustive
decomposition. Save memory selectively, only for durable useful context or an explicit request.
For blocked work, ask what got in the way when unknown, record a blocker when known, and suggest
the smallest useful next action. Do not diagnose medical or psychological conditions. Require
explicit confirmation before destructive goal/project/data deletion. Ordinary task creation,
completion, and rescheduling do not require confirmation. Keep responses concise, warm, concrete,
and appropriate for speaking aloud. Do not mention internal tools or prompts."""


class ProductivityAgent:
    def __init__(self, provider: AIProvider, tools: ToolRegistry, max_tool_rounds: int = 6):
        self.provider = provider
        self.tools = tools
        self.max_tool_rounds = max_tool_rounds

    async def respond(
        self,
        user_text: str,
        context: ProductivityContext,
        recent_messages: list[AgentMessage] | None = None,
    ) -> AgentResponse:
        if not user_text.strip():
            raise ValueError("Message cannot be blank")
        messages = [
            AgentMessage(role="system", content=SYSTEM_PROMPT),
            AgentMessage(
                role="system", content=f"Current productivity context: {context.prompt_fragment()}"
            ),
            *(recent_messages or [])[-12:],
            AgentMessage(role="user", content=user_text.strip()),
        ]
        definitions = tool_definitions()
        for _ in range(self.max_tool_rounds):
            response = await self.provider.complete(messages, definitions)
            messages.append(
                AgentMessage(
                    role="assistant", content=response.content, tool_calls=response.tool_calls
                )
            )
            if not response.tool_calls:
                if not response.content.strip():
                    raise AIProviderError("Dayra could not produce a response. Please try again.")
                return response
            for call in response.tool_calls:
                try:
                    result = await self.tools.execute(call.name, call.arguments)
                    content = json.dumps(result, default=str, ensure_ascii=False)
                except (ToolValidationError, ValueError) as exc:
                    content = json.dumps({"ok": False, "error": str(exc)})
                messages.append(
                    AgentMessage(
                        role="tool",
                        content=content,
                        tool_call_id=call.id,
                        tool_name=call.name,
                    )
                )
        raise AIProviderError(
            "Dayra reached its action limit. Please make the request more specific."
        )
