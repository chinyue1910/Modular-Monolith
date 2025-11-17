from functools import cache
from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Dafin"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"


@cache
def get_settings() -> Settings:
    return Settings()
