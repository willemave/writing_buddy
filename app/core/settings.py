"""Application configuration using pydantic-settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Writing Buddy"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"

    # API
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default=["http://localhost:5173", "http://localhost:3000"])

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/writingbuddy.db"

    # Redis (for job queue)
    redis_url: str = "redis://localhost:6379"

    # File storage
    storage_path: Path = Path("./data/storage")

    # AI Provider
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    default_model: str = "gpt-4o-mini"

    # Agent settings
    agent_timeout_seconds: int = 120
    max_retries: int = 3

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == "development"

    @property
    def database_path(self) -> Path:
        """Extract database file path from URL."""
        if "sqlite" in self.database_url:
            path_str = self.database_url.split("///")[-1]
            return Path(path_str)
        return Path("./data/writingbuddy.db")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
