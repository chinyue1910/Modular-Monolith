from functools import cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    REDIS_ADDRESS: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0


@cache
def get_settings() -> Settings:
    return Settings()
