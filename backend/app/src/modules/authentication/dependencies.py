from typing import Annotated

from fastapi import Depends

from fastapi.security import OAuth2PasswordBearer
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
from src.seedwork.infrastructure.database import SessionDep


async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()


async def get_password_provider() -> PwdlibPasswordProvider:
    return PwdlibPasswordProvider()


async def get_otp_provider() -> TotpProvider:
    return TotpProvider()


async def get_token_provider() -> JwtTokenProvider:
    return JwtTokenProvider()


async def get_user_repository(session: SessionDep) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


class AuthenticationModule:
    def __init__(
        self,
        user_repository: Annotated[UserRepository, Depends(get_user_repository)],
        permission_assembler: Annotated[PermissionAssembler, Depends(get_permission_assembler)],
        password_provider: Annotated[PasswordProvider, Depends(get_password_provider)],
        otp_provider: Annotated[OtpProvider, Depends(get_otp_provider)],
        token_provider: Annotated[TokenProvider, Depends(get_token_provider)],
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


AuthenticationModuleDep = Annotated[AuthenticationModule, Depends(AuthenticationModule)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="authentication/login")


async def get_current_user_provider(
    token: Annotated[str, Depends(oauth2_scheme)],
    token_provider: Annotated[TokenProvider, Depends(get_token_provider)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> CurrentUserProvider:
    return CurrentUserProvider(
        token=token, token_provider=token_provider, user_repository=user_repository
    )


OAuth2ProviderDep = Annotated[OAuth2Provider, Depends(get_current_user_provider)]
