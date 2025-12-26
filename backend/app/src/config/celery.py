from functools import cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    BROKER_ADDRESS: str = "redis://redis:6379/1"
    BACKEND_ADDRESS: str = "redis://redis:6379/2"


@cache
def get_settings() -> Settings:
    return Settings()
