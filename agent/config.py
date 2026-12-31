"""Application configuration loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime settings for the local-first Edexcel 9PH0 Physics Agent."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Pluggable LLM settings
    llm_provider: str = Field(default="offline", alias="LLM_PROVIDER")
    llm_model: str = Field(default="gemini-2.5-flash", alias="LLM_MODEL")
    llm_temperature: float = Field(default=0.2, alias="LLM_TEMPERATURE")
    llm_timeout_seconds: float = Field(default=60.0, alias="LLM_TIMEOUT_SECONDS")

    # Provider API keys (never logged or returned)
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")

    # Custom endpoints
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        alias="OPENAI_BASE_URL",
    )
    ollama_base_url: str = Field(
        default="http://127.0.0.1:11434",
        alias="OLLAMA_BASE_URL",
    )

    # Local storage paths
    database_path: str = Field(default="data/aphysics.db", alias="DATABASE_PATH")
    kb_edexcel_dir: str = Field(default="knowledge_base/edexcel", alias="KB_EDEXCEL_DIR")
    kb_pmt_dir: str = Field(default="knowledge_base/pmt", alias="KB_PMT_DIR")

    # Server bind settings
    app_host: str = Field(default="127.0.0.1", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")

    def resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        return path if path.is_absolute() else PROJECT_ROOT / path

    @property
    def db_file(self) -> Path:
        return self.resolve_path(self.database_path)

    @property
    def edexcel_dir(self) -> Path:
        return self.resolve_path(self.kb_edexcel_dir)

    @property
    def pmt_dir(self) -> Path:
        return self.resolve_path(self.kb_pmt_dir)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
