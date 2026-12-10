from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from FFOS_* environment variables or a .env file."""

    model_config = SettingsConfigDict(env_prefix="FFOS_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./ffos.db"
    debug: bool = False
