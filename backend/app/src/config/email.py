from functools import cache
from typing import ClassVar

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    SMTP_PORT: int = 587
    SMTP_HOST: str = "smtp-mail.outlook.com"
    SMTP_USER: str = "[EMAIL_ADDRESS]"
    SMTP_PASSWORD: str = "[EMAIL_PASSWORD]"
    EMAILS_FROM_EMAIL: str = "[EMAIL_ADDRESS]"

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@cache
def get_settings() -> Settings:
    return Settings()
