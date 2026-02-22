from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://legal:legal@localhost:5432/legal"

    # Anthropic
    ANTHROPIC_API_KEY: str = ""

    # Storage
    STORAGE_ROOT: Path = Path("./storage/documents")

    # App
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"

    # API Authentication
    API_KEY: str = "change-me-in-production"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Extraction defaults
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"

    # Contract generation
    CLAUDE_GENERATION_MODEL: str = "claude-sonnet-4-20250514"
    TEMPLATES_DIR: Path = Path(__file__).parent / "generation" / "templates"
    FORMATS_DIR: Path = Path(__file__).parent.parent / "formats"

    # Alert thresholds (days before expiration)
    ALERT_THRESHOLDS: list[int] = [30, 15, 7, 1]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


settings = Settings()
