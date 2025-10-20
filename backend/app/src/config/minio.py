from functools import cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    MINIO_ADDRESS: str = "minio"
    MINIO_PORT: int = 9000
    MINIO_USER: str = "acmepoint"
    MINIO_PASSWORD: str = "93614849"


@cache
def get_settings() -> Settings:
    return Settings()
