from typing import Annotated

from fastapi import Depends

from src.config import minio_settings, redis_settings
from src.modules.shared.application import shared_module

from ..application.providers import (
    CacheProvider,
    EmbedProvider,
    OtpProvider,
    PasswordProvider,
    StorageProvider,
)
from .providers import (
    MinioStorageProvider,
    PwdlibPasswordProvider,
    RedisCacheProvider,
    TotpProvider,
    GenAIEmbedProvider,
)


@shared_module.register_dependency(CacheProvider)
async def get_cache_provider() -> RedisCacheProvider:
    return RedisCacheProvider(
        host=redis_settings.REDIS_ADDRESS,
        port=redis_settings.REDIS_PORT,
        db=redis_settings.REDIS_DB,
    )


CacheProviderDep = Annotated[CacheProvider, Depends(get_cache_provider)]


@shared_module.register_dependency(StorageProvider)
async def get_storage_provider() -> MinioStorageProvider:
    return MinioStorageProvider(
        endpoint=f"{minio_settings.MINIO_ADDRESS}:{minio_settings.MINIO_PORT}",
        access_key=minio_settings.MINIO_USER,
        secret_key=minio_settings.MINIO_PASSWORD,
    )


@shared_module.register_dependency(PasswordProvider)
async def get_password_provider() -> PwdlibPasswordProvider:
    return PwdlibPasswordProvider()


@shared_module.register_dependency(OtpProvider)
async def get_otp_provider() -> TotpProvider:
    return TotpProvider()


@shared_module.register_dependency(EmbedProvider)
async def get_embed_provider() -> GenAIEmbedProvider:
    return GenAIEmbedProvider()
