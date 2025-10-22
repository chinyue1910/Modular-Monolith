from .application.providers import (
    CacheProvider,
    ConnectionProvider,
    EmailProvider,
    NotifyProvider,
    StorageProvider,
    UnitOfWorkProvider,
    TokenProvider,
    OAuth2Provider,
)
from typing import Annotated
from .infrastructure.providers import (
    RedisCacheProvider,
    WebSocketConnectionProvider,
    SMTPEmailProvider,
    WebSocketNotifyProvider,
    MinioStorageProvider,
    UnitOfWork,
    JwtTokenProvider,
    CurrentUserProvider,
)

from fastapi import Depends


class SharedModule:
    def __init__(
        self,
        cache_provider: Annotated[CacheProvider, Depends(RedisCacheProvider)],
        connection_provider: Annotated[ConnectionProvider, Depends(WebSocketConnectionProvider)],
        email_provider: Annotated[EmailProvider, Depends(SMTPEmailProvider)],
        notify_provider: Annotated[NotifyProvider, Depends(WebSocketNotifyProvider)],
        storage_provider: Annotated[StorageProvider, Depends(MinioStorageProvider)],
        uow_provider: Annotated[UnitOfWorkProvider, Depends(UnitOfWork)],
        token_provider: Annotated[TokenProvider, Depends(JwtTokenProvider)],
    ):
        self._dependencies = {
            CacheProvider: cache_provider,
            ConnectionProvider: connection_provider,
            EmailProvider: email_provider,
            NotifyProvider: notify_provider,
            StorageProvider: storage_provider,
            UnitOfWorkProvider: uow_provider,
            TokenProvider: token_provider,
        }

    @property
    def dependencies(self):
        return self._dependencies


SharedModuleDep = Annotated[SharedModule, Depends(SharedModule)]

OAuth2ProviderDep = Annotated[OAuth2Provider, Depends(CurrentUserProvider)]
