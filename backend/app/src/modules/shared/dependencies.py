from typing import Annotated

from fastapi import BackgroundTasks, Depends

from src.config import email_settings, minio_settings, redis_settings
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.seedwork.dependencies import CoreContainer
from .application.providers import (
    CacheProvider,
    ConnectionProvider,
    EmailProvider,
    NotifyProvider,
    StorageProvider,
)
from .infrastructure.providers import (
    MinioStorageProvider,
    RedisCacheProvider,
    SMTPEmailProvider,
    WebSocketConnectionProvider,
    WebSocketNotifyProvider,
)


async def get_cache_provider() -> RedisCacheProvider:
    return RedisCacheProvider(
        host=redis_settings.REDIS_ADDRESS,
        port=redis_settings.REDIS_PORT,
        db=redis_settings.REDIS_DB,
    )


CacheProviderDep = Annotated[CacheProvider, Depends(get_cache_provider)]


async def get_email_provider(background_tasks: BackgroundTasks) -> SMTPEmailProvider:
    return SMTPEmailProvider(
        background_tasks=background_tasks,
        host=email_settings.SMTP_HOST,
        port=email_settings.SMTP_PORT,
        user=email_settings.SMTP_USER,
        password=email_settings.SMTP_PASSWORD,
    )


EmailProviderDep = Annotated[EmailProvider, Depends(get_email_provider)]


async def get_notify_provider() -> WebSocketNotifyProvider:
    return WebSocketNotifyProvider(JwtTokenProvider())


NotifyProviderDep = Annotated[NotifyProvider, Depends(get_notify_provider)]


async def get_storage_provider() -> MinioStorageProvider:
    return MinioStorageProvider(
        endpoint=f"{minio_settings.MINIO_ADDRESS}:{minio_settings.MINIO_PORT}",
        access_key=minio_settings.MINIO_USER,
        secret_key=minio_settings.MINIO_PASSWORD,
    )


StorageProviderDep = Annotated[StorageProvider, Depends(get_storage_provider)]


ConnectionProviderDep = Annotated[ConnectionProvider, Depends(WebSocketConnectionProvider)]


class Container(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                CacheProvider: CacheProviderDep,
                EmailProvider: EmailProviderDep,
                NotifyProvider: NotifyProviderDep,
                StorageProvider: StorageProviderDep,
            }
        )
