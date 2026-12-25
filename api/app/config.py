"""Settings, read from environment variables or a local .env file."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_ignore_empty=True, extra="ignore"
    )

    database_url: str
    # Signs the sign-in cookie. No default, so the app cannot start with a weak one.
    jwt_secret: str = Field(min_length=32)
    session_hours: int = 8
    # Browsers send a "secure" cookie over https only. Turn off for local http.
    cookie_secure: bool = True

    # Optional: without it, everything works except reading files.
    anthropic_api_key: SecretStr | None = None
    claude_model: str = "claude-opus-5-6"
    # Each file read costs money, so both limits count the last 24 hours.
    daily_reads_per_company: int = 20
    daily_reads_total: int = 100
    daily_reads_per_demo: int = 3
    max_demos_per_day: int = 200


settings = Settings()
