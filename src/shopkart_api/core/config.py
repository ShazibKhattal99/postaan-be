from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_prefix="SHOPKART_", extra="ignore")

    environment: str = "development"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./shopkart.db"
    jwt_secret: str = "change-this-in-development"
    access_token_minutes: int = 60
    admin_email: str = "admin@example.com"
    admin_password: str = "change-this-before-production"
    allowed_origins: str = "http://127.0.0.1:4173,http://localhost:4173"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one immutable configuration instance per process."""
    return Settings()
