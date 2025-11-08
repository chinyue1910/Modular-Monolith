from .application.providers import (
    CacheProvider,
    ConnectionProvider,
    EmailProvider,
    NotifyProvider,
    StorageProvider,
)
from typing import Annotated
from .infrastructure.providers import (
    RedisCacheProvider,
    WebSocketConnectionProvider,
    SMTPEmailProvider,
    WebSocketNotifyProvider,
    MinioStorageProvider,
)

from fastapi import Depends, BackgroundTasks
from src.config import redis_settings, email_settings, minio_settings
from src.modules.authentication.infrastructure.providers import JwtTokenProvider


async def get_cache_provider() -> RedisCacheProvider:
    return RedisCacheProvider(
        host=redis_settings.REDIS_ADDRESS,
        port=redis_settings.REDIS_PORT,
        db=redis_settings.REDIS_DB,
    )


async def get_email_provider(background_tasks: BackgroundTasks) -> SMTPEmailProvider:
    return SMTPEmailProvider(
        background_tasks=background_tasks,
        host=email_settings.SMTP_HOST,
        port=email_settings.SMTP_PORT,
        user=email_settings.SMTP_USER,
        password=email_settings.SMTP_PASSWORD,
    )


async def get_notify_provider() -> WebSocketNotifyProvider:
    return WebSocketNotifyProvider(JwtTokenProvider())


async def get_storage_provider() -> MinioStorageProvider:
    return MinioStorageProvider(
        endpoint=f"{minio_settings.MINIO_ADDRESS}:{minio_settings.MINIO_PORT}",
        access_key=minio_settings.MINIO_USER,
        secret_key=minio_settings.MINIO_PASSWORD,
    )


class SharedModule:
    def __init__(
        self,
        cache_provider: Annotated[CacheProvider, Depends(get_cache_provider)],
        email_provider: Annotated[EmailProvider, Depends(get_email_provider)],
        notify_provider: Annotated[NotifyProvider, Depends(get_notify_provider)],
        storage_provider: Annotated[StorageProvider, Depends(get_storage_provider)],
    ):
        self._dependencies = {
            CacheProvider: cache_provider,
            EmailProvider: email_provider,
            NotifyProvider: notify_provider,
            StorageProvider: storage_provider,
        }

    @property
    def dependencies(self):
        return self._dependencies


SharedModuleDep = Annotated[SharedModule, Depends(SharedModule)]

ConnectionProviderDep = Annotated[ConnectionProvider, Depends(WebSocketConnectionProvider)]
