from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "Dayra API"
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+asyncpg://dayra:dayra@localhost/dayra"
    database_connect_timeout_seconds: int = Field(default=20, ge=5, le=120)
    secret_key: str = Field(default="development-only-secret-change-me-please", min_length=32)
    access_token_expire_minutes: int = Field(default=15, ge=5, le=43200)
    refresh_token_expire_days: int = Field(default=30, ge=1, le=365)
    allowed_origins: str = "*"
    ai_provider: Literal["groq", "openai", "anthropic", "gemini"] = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    openai_api_key: str = ""
    openai_model: str = "gpt-5-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    voice_transcription_provider: str = "groq"
    voice_transcription_model: str = "whisper-large-v3-turbo"

    @field_validator("database_url")
    @classmethod
    def normalize_database_driver(cls, value: str) -> str:
        if value.startswith("postgres://"):
            value = value.replace("postgres://", "postgresql+asyncpg://", 1)
        elif value.startswith("postgresql://"):
            value = value.replace("postgresql://", "postgresql+asyncpg://", 1)

        # Neon supplies libpq query parameters. asyncpg uses `ssl` instead of
        # `sslmode` and does not accept `channel_binding` as a connect keyword.
        if value.startswith("postgresql+asyncpg://"):
            parts = urlsplit(value)
            query = dict(parse_qsl(parts.query, keep_blank_values=True))
            ssl_mode = query.pop("sslmode", None)
            query.pop("channel_binding", None)
            if ssl_mode and ssl_mode != "disable":
                query["ssl"] = ssl_mode
            value = urlunsplit(
                (parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)
            )
        return value

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
