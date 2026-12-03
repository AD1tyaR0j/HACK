"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with safe offline-first defaults."""

    model_config = SettingsConfigDict(
        env_prefix="BRIEFREADY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BriefReady"
    max_request_chars: int = Field(default=25_000, ge=500, le=200_000)
    llm_api_key: str | None = None
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_timeout_seconds: float = Field(default=8.0, ge=1.0, le=60.0)

    def resolved_llm_config(self) -> tuple[str, str, str] | None:
        """Return (api_key, base_url, model) when an optional LLM is configured."""
        api_key = (
            self.llm_api_key
            or os.getenv("OPENAI_API_KEY")
            or os.getenv("GROQ_API_KEY")
        )
        if not api_key or not api_key.strip():
            return None

        api_key = api_key.strip()
        is_groq = bool(
            (not self.llm_api_key and not os.getenv("OPENAI_API_KEY") and os.getenv("GROQ_API_KEY"))
            or api_key.startswith("gsk_")
        )
        base_url = (
            self.llm_base_url
            or ("https://api.groq.com/openai/v1" if is_groq else "https://api.openai.com/v1")
        ).rstrip("/")
        model = self.llm_model or (
            "llama-3.3-70b-versatile" if "groq.com" in base_url else "gpt-4o-mini"
        )
        return api_key, base_url, model


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
