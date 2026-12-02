"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings. Values can be overridden by a backend/.env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "datagov"
    environment: str = "local"
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5173"]
    database_url: str = (
        "mysql+pymysql://datagov:datagov@localhost:3306/datagov?charset=utf8mb4"
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings so env files are read only once."""
    return Settings()


settings = get_settings()
