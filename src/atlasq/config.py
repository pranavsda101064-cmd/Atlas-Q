"""Application configuration."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_prefix="ATLASQ_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ATLAS-Q"
    env: str = "development"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./atlasq.db"
    data_root: Path = Path("./data")
    artifact_root: Path = Path("./artifacts")

    cors_origins: str = "http://localhost:5173"

    sima_remote_enabled: bool = False
    sima_ssh_host: str | None = None
    sima_ssh_user: str | None = None
    sima_ssh_key: str | None = None
    sima_devkit_host: str | None = None

    default_page_size: int = Field(default=50, ge=1, le=500)
    sync_on_startup: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def ensure_directories(self) -> None:
        """Create runtime data directories if they do not exist."""
        self.data_root.mkdir(parents=True, exist_ok=True)
        self.artifact_root.mkdir(parents=True, exist_ok=True)
        (self.artifact_root / "datasets").mkdir(parents=True, exist_ok=True)
        (self.artifact_root / "models").mkdir(parents=True, exist_ok=True)
        (self.artifact_root / "calibration").mkdir(parents=True, exist_ok=True)
        (self.artifact_root / "sima").mkdir(parents=True, exist_ok=True)
        (self.artifact_root / "results").mkdir(parents=True, exist_ok=True)
        (self.artifact_root / "reports").mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
