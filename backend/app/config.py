from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    alter_env: Literal["development", "testing", "production"] = "development"
    alter_version: str = "0.1.0"
    alter_log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    alter_web_origin: str = "http://127.0.0.1:3000"
    postgres_db: str = "alter"
    postgres_user: str = "alter"
    postgres_password: SecretStr = Field(min_length=16)
    redis_url: SecretStr = SecretStr("redis://redis:6379/0")
    alter_bootstrap_secret: SecretStr | None = None
    alter_secure_cookies: bool = False
    alter_session_hours: int = Field(default=24, ge=1, le=168)
    alter_argon_memory: int = Field(default=65536, ge=19456, le=131072)
    alter_argon_time: int = Field(default=3, ge=2, le=6)
    alter_argon_parallelism: int = Field(default=2, ge=1, le=4)
    alter_login_attempts: int = Field(default=8, ge=1, le=100)
    alter_rate_seconds: int = Field(default=60, ge=10, le=3600)

    @model_validator(mode="after")
    def validate_web_origin(self):
        origin = urlsplit(self.alter_web_origin)
        local = origin.hostname in {"127.0.0.1", "localhost", "::1"}
        test_origin = self.alter_env == "testing" and self.alter_web_origin == "http://web:3000"
        if (
            origin.scheme not in {"http", "https"}
            or not origin.hostname
            or origin.username is not None
            or origin.path or origin.query or origin.fragment
            or (origin.scheme == "http" and not (local or test_origin))
        ):
            raise ValueError("Use an HTTPS web origin or a loopback HTTP development origin")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

