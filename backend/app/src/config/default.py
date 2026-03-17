from functools import cache
from typing import Literal, ClassVar

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Dafin"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"
    GEMINI_API_KEY: str = "[GCP_API_KEY]"

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@cache
def get_settings() -> Settings:
    return Settings()
