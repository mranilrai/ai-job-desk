"""Settings, read from environment variables or a local .env file."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    # Signs the sign-in cookie. No default, so the app cannot start with a weak one.
    jwt_secret: str = Field(min_length=32)
    session_hours: int = 8
    # Browsers send a "secure" cookie over https only. Turn off for local http.
    cookie_secure: bool = True


settings = Settings()
