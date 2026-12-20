from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_prefix="SHOPKART_", extra="ignore")

    environment: str = "development"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one immutable configuration instance per process."""
    return Settings()
