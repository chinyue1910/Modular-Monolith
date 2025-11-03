from functools import cache
from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Dafin"
    BACKEND_HOST: str = "http://localhost:5102"
    FRONTEND_HOST: str = "http://localhost:3000"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"


@cache
def get_settings() -> Settings:
    return Settings()
