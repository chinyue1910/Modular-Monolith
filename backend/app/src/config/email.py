from pydantic_settings import BaseSettings
from functools import cache


class Settings(BaseSettings):
    SMTP_PORT: int = 587
    SMTP_HOST: str | None = "smtp-mail.outlook.com"
    SMTP_USER: str | None = "milochuang@acmepoint.com"
    SMTP_PASSWORD: str | None = "pjrvtkdxfyvdjvnn"
    EMAILS_FROM_EMAIL: str | None = "milochuang@acmepoint.com"


@cache
def get_settings() -> Settings:
    return Settings()
