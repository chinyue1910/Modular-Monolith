from typing import Annotated

from fastapi import Depends

from .application.assemblers import PermissionAssembler
from .application.providers import OAuth2Provider, OtpProvider, PasswordProvider, TokenProvider
from .domain.repositories import UserRepository
from .infrastructure.providers import (
    CurrentUserProvider,
    JwtTokenProvider,
    PwdlibPasswordProvider,
    TotpProvider,
)
from .infrastructure.repositories import SqlAlchemyUserRepository


class AuthenticationModule:
    def __init__(
        self,
        permission_assembler: Annotated[PermissionAssembler, Depends(PermissionAssembler)],
        password_provider: Annotated[PasswordProvider, Depends(PwdlibPasswordProvider)],
        otp_provider: Annotated[OtpProvider, Depends(TotpProvider)],
        token_provider: Annotated[TokenProvider, Depends(JwtTokenProvider)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        self._dependencies = {
            PermissionAssembler: permission_assembler,
            PasswordProvider: password_provider,
            OtpProvider: otp_provider,
            TokenProvider: token_provider,
            UserRepository: user_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


OAuth2ProviderDep = Annotated[OAuth2Provider, Depends(CurrentUserProvider)]


AuthenticationModuleDep = Annotated[AuthenticationModule, Depends(AuthenticationModule)]
