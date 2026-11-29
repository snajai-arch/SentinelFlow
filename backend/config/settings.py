
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Gemini configuration
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"

    virustotal_api_key: str | None = None
    urlhaus_auth_key: str | None = None

    # Database configuration
    database_path: str = "data/sentinelflow.db"

    # Agent safety limits
    agent_max_iterations: int = 6
    tool_timeout_seconds: int = 15

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
