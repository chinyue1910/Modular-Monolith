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

from fastapi import Depends


class SharedModule:
    def __init__(
        self,
        cache_provider: Annotated[CacheProvider, Depends(RedisCacheProvider)],
        email_provider: Annotated[EmailProvider, Depends(SMTPEmailProvider)],
        notify_provider: Annotated[NotifyProvider, Depends(WebSocketNotifyProvider)],
        storage_provider: Annotated[StorageProvider, Depends(MinioStorageProvider)],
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
