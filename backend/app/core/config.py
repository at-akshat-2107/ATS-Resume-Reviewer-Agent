"""
Application configuration — single source of truth for all env vars.

Loaded once at startup via Pydantic Settings; validated at import time
so misconfiguration fails fast rather than at request time.

Usage:
    from app.core.config import settings
    settings.groq_api_key
    settings.database_url
"""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────────────────────────────────
    groq_api_key: str = Field(..., alias="GROQ_API_KEY")
    llm_model: str = Field("llama-3.3-70b-versatile", alias="LLM_MODEL")
    llm_temperature: float = Field(0.3, alias="LLM_TEMPERATURE", ge=0.0, le=1.0)
    llm_max_tokens: int = Field(4096, alias="LLM_MAX_TOKENS", gt=0)
    llm_max_retries: int = Field(3, alias="LLM_MAX_RETRIES", gt=0)

    # ── Database ──────────────────────────────────────────────────────────────
    database_url: str = Field("sqlite:///./ats_resume.db", alias="DATABASE_URL")

    # ── API ──────────────────────────────────────────────────────────────────
    api_host: str = Field("0.0.0.0", alias="API_HOST")
    api_port: int = Field(8000, alias="API_PORT")
    api_reload: bool = Field(False, alias="API_RELOAD")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        alias="CORS_ORIGINS",
    )

    # ── File upload ───────────────────────────────────────────────────────────
    max_file_size_mb: int = Field(5, alias="MAX_FILE_SIZE_MB", gt=0, le=50)
    upload_dir: Path = Field(Path("./uploads"), alias="UPLOAD_DIR")

    # ── Environment ───────────────────────────────────────────────────────────
    environment: str = Field("development", alias="ENVIRONMENT")
    debug: bool = Field(False, alias="DEBUG")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("upload_dir", mode="before")
    @classmethod
    def ensure_upload_dir(cls, v):
        path = Path(v)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Cached settings instance — loaded once per process.
    Use this in FastAPI Depends() to inject settings.
    """
    return Settings()


# Module-level singleton for direct imports
settings: Settings = get_settings()
