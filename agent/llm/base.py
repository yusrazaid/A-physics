"""Base protocol and models for pluggable LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ChatMessage:
    role: str  # "user" | "assistant" | "system"
    content: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    provider: str
    model: str
    usage: dict[str, int] = field(default_factory=dict)


class LLMProvider(ABC):
    """Abstract interface implemented by all pluggable LLM backends."""

    provider_name: str = "base"
    model_name: str = "unknown"

    @abstractmethod
    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate a complete response for the given conversation."""

    async def stream(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
    ) -> AsyncIterator[str]:
        """Stream response chunks (defaults to chunking generate() output)."""
        resp = await self.generate(
            messages,
            system_prompt=system_prompt,
            temperature=temperature,
            json_mode=False,
        )
        words = resp.content.split(" ")
        for idx, word in enumerate(words):
            yield word + ("" if idx == len(words) - 1 else " ")
