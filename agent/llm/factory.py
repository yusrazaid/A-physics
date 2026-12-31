"""Factory that instantiates the configured LLM provider from Settings."""

from __future__ import annotations

from agent.config import Settings
from agent.llm.base import LLMProvider
from agent.llm.providers import (
    AnthropicProvider,
    GeminiProvider,
    OfflineRuleProvider,
    OllamaProvider,
    OpenAICompatProvider,
)


def create_llm_provider(settings: Settings) -> LLMProvider:
    """Return the active LLMProvider configured via .env, with safe offline fallback."""
    provider = settings.llm_provider.strip().lower()

    if provider == "gemini":
        if not settings.gemini_api_key:
            return OfflineRuleProvider(reason="GEMINI_API_KEY not set")
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )

    if provider == "openai":
        if not settings.openai_api_key:
            return OfflineRuleProvider(reason="OPENAI_API_KEY not set")
        return OpenAICompatProvider(
            api_key=settings.openai_api_key,
            model=settings.llm_model,
            base_url=settings.openai_base_url,
            provider_label="openai",
            timeout=settings.llm_timeout_seconds,
        )

    if provider == "openai_compat":
        return OpenAICompatProvider(
            api_key=settings.openai_api_key,
            model=settings.llm_model,
            base_url=settings.openai_base_url,
            provider_label="openai_compat",
            timeout=settings.llm_timeout_seconds,
        )

    if provider == "anthropic":
        if not settings.anthropic_api_key:
            return OfflineRuleProvider(reason="ANTHROPIC_API_KEY not set")
        return AnthropicProvider(
            api_key=settings.anthropic_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )

    if provider == "ollama":
        return OllamaProvider(
            model=settings.llm_model,
            base_url=settings.ollama_base_url,
            timeout=max(settings.llm_timeout_seconds, 90.0),
        )

    return OfflineRuleProvider(reason="configured_offline")
