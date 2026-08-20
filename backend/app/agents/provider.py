from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any, Literal
from uuid import uuid4

import httpx
from pydantic import BaseModel, Field

from app.agents.contracts import AgentMessage, AgentResponse, ToolCall, ToolDefinition

ProviderName = Literal["openai", "groq", "anthropic", "gemini"]


class AIProviderError(RuntimeError):
    """A safe, provider-independent error suitable for translating to HTTP 503."""


class ProviderConfig(BaseModel):
    provider: ProviderName = "groq"
    api_key: str = Field(min_length=1)
    model: str
    timeout_seconds: float = Field(default=45, ge=1, le=180)


class AIProvider(ABC):
    def __init__(self, config: ProviderConfig, client: httpx.AsyncClient | None = None):
        self.config = config
        self._client = client or httpx.AsyncClient(timeout=config.timeout_seconds)

    @abstractmethod
    async def complete(
        self, messages: list[AgentMessage], tools: list[ToolDefinition]
    ) -> AgentResponse: ...

    async def _post(
        self, url: str, *, headers: dict[str, str], payload: dict[str, Any]
    ) -> dict[str, Any]:
        try:
            response = await self._client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AIProviderError(
                f"{self.config.provider.capitalize()} is temporarily unavailable. Please try again."
            ) from exc


class OpenAICompatibleProvider(AIProvider):
    def __init__(
        self, config: ProviderConfig, base_url: str, client: httpx.AsyncClient | None = None
    ):
        super().__init__(config, client)
        self.base_url = base_url.rstrip("/")

    async def complete(
        self, messages: list[AgentMessage], tools: list[ToolDefinition]
    ) -> AgentResponse:
        wire_messages: list[dict[str, Any]] = []
        for message in messages:
            item: dict[str, Any] = {"role": message.role, "content": message.content or None}
            if message.tool_calls:
                item["tool_calls"] = [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                    }
                    for call in message.tool_calls
                ]
            if message.role == "tool":
                item["tool_call_id"] = message.tool_call_id
            wire_messages.append(item)
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": wire_messages,
            "temperature": 0.2,
        }
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.input_schema,
                    },
                }
                for tool in tools
            ]
            payload["tool_choice"] = "auto"
        data = await self._post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.config.api_key}"},
            payload=payload,
        )
        try:
            response_message = data["choices"][0]["message"]
            calls = [
                ToolCall(
                    id=item["id"],
                    name=item["function"]["name"],
                    arguments=json.loads(item["function"]["arguments"]),
                )
                for item in response_message.get("tool_calls", [])
            ]
            return AgentResponse(
                content=response_message.get("content") or "",
                tool_calls=calls,
                provider=self.config.provider,
                model=data.get("model", self.config.model),
            )
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIProviderError(
                "The AI provider returned an invalid response. Please try again."
            ) from exc


class AnthropicProvider(AIProvider):
    async def complete(
        self, messages: list[AgentMessage], tools: list[ToolDefinition]
    ) -> AgentResponse:
        system = "\n\n".join(message.content for message in messages if message.role == "system")
        wire_messages: list[dict[str, Any]] = []
        for message in messages:
            if message.role == "system":
                continue
            if message.role == "assistant" and message.tool_calls:
                content: list[dict[str, Any]] = []
                if message.content:
                    content.append({"type": "text", "text": message.content})
                content.extend(
                    {"type": "tool_use", "id": call.id, "name": call.name, "input": call.arguments}
                    for call in message.tool_calls
                )
                wire_messages.append({"role": "assistant", "content": content})
            elif message.role == "tool":
                wire_messages.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": message.tool_call_id,
                                "content": message.content,
                            }
                        ],
                    }
                )
            else:
                wire_messages.append({"role": message.role, "content": message.content})
        payload: dict[str, Any] = {
            "model": self.config.model,
            "max_tokens": 1200,
            "system": system,
            "messages": wire_messages,
            "temperature": 0.2,
        }
        if tools:
            payload["tools"] = [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.input_schema,
                }
                for tool in tools
            ]
        data = await self._post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.config.api_key,
                "anthropic-version": "2023-06-01",
            },
            payload=payload,
        )
        try:
            content = data["content"]
            text = "\n".join(block["text"] for block in content if block["type"] == "text")
            calls = [
                ToolCall(id=block["id"], name=block["name"], arguments=block["input"])
                for block in content
                if block["type"] == "tool_use"
            ]
            return AgentResponse(
                content=text, tool_calls=calls, provider="anthropic", model=data["model"]
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise AIProviderError(
                "Anthropic returned an invalid response. Please try again."
            ) from exc


class GeminiProvider(AIProvider):
    async def complete(
        self, messages: list[AgentMessage], tools: list[ToolDefinition]
    ) -> AgentResponse:
        system = "\n\n".join(message.content for message in messages if message.role == "system")
        contents: list[dict[str, Any]] = []
        for message in messages:
            if message.role == "system":
                continue
            role = "model" if message.role == "assistant" else "user"
            parts: list[dict[str, Any]] = []
            if message.content:
                parts.append({"text": message.content})
            parts.extend(
                {"functionCall": {"name": call.name, "args": call.arguments}}
                for call in message.tool_calls
            )
            if message.role == "tool":
                parts = [
                    {
                        "functionResponse": {
                            "name": message.tool_name,
                            "response": {"result": message.content},
                        }
                    }
                ]
            contents.append({"role": role, "parts": parts})
        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1200},
        }
        if tools:
            payload["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": tool.name,
                            "description": tool.description,
                            "parametersJsonSchema": tool.input_schema,
                        }
                        for tool in tools
                    ]
                }
            ]
        data = await self._post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.config.model}:generateContent",
            headers={"x-goog-api-key": self.config.api_key},
            payload=payload,
        )
        try:
            parts = data["candidates"][0]["content"]["parts"]
            text = "\n".join(part["text"] for part in parts if "text" in part)
            calls = [
                ToolCall(
                    id=f"gemini-{uuid4()}",
                    name=part["functionCall"]["name"],
                    arguments=part["functionCall"].get("args", {}),
                )
                for part in parts
                if "functionCall" in part
            ]
            return AgentResponse(
                content=text, tool_calls=calls, provider="gemini", model=self.config.model
            )
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIProviderError("Gemini returned an invalid response. Please try again.") from exc


def build_provider(config: ProviderConfig, client: httpx.AsyncClient | None = None) -> AIProvider:
    if config.provider == "openai":
        return OpenAICompatibleProvider(config, "https://api.openai.com/v1", client)
    if config.provider == "groq":
        return OpenAICompatibleProvider(config, "https://api.groq.com/openai/v1", client)
    if config.provider == "anthropic":
        return AnthropicProvider(config, client)
    if config.provider == "gemini":
        return GeminiProvider(config, client)
    raise ValueError(f"Unsupported AI provider: {config.provider}")
