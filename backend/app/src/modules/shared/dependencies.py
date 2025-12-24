from typing import Annotated

from fastapi import Depends

from src.config import minio_settings, redis_settings
from src.seedwork.dependencies import CoreContainer

from .application.providers import CacheProvider, StorageProvider
from .infrastructure.providers import MinioStorageProvider, RedisCacheProvider


async def get_cache_provider() -> RedisCacheProvider:
    return RedisCacheProvider(
        host=redis_settings.REDIS_ADDRESS,
        port=redis_settings.REDIS_PORT,
        db=redis_settings.REDIS_DB,
    )


CacheProviderDep = Annotated[CacheProvider, Depends(get_cache_provider)]


async def get_storage_provider() -> MinioStorageProvider:
    return MinioStorageProvider(
        endpoint=f"{minio_settings.MINIO_ADDRESS}:{minio_settings.MINIO_PORT}",
        access_key=minio_settings.MINIO_USER,
        secret_key=minio_settings.MINIO_PASSWORD,
    )


StorageProviderDep = Annotated[StorageProvider, Depends(get_storage_provider)]


class Container(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                CacheProvider: Annotated[CacheProvider, Depends(get_cache_provider)],
                StorageProvider: Annotated[StorageProvider, Depends(get_storage_provider)],
            }
        )
