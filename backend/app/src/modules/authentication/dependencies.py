import secrets
from typing import Annotated
from datetime import timedelta

from fastapi import Depends

from src.config import default_settings

from .domain.repositories import UserRepository
from .application.providers import OtpProvider, PasswordProvider, TokenProvider
from .infrastructure.providers import JwtTokenProvider, PasslibPasswordProvider, TotpProvider
from .infrastructure.repositories import SqlAlchemyUserRepository


async def get_token_provider() -> JwtTokenProvider:
    return JwtTokenProvider(
        secret_key=secrets.token_urlsafe(),
        algorithm="HS256",
        expires_delta=timedelta(days=1),
    )


async def get_otp_provider() -> TotpProvider:
    return TotpProvider(issuer=default_settings.PROJECT_NAME)


class AuthenticationModuleDependencies:
    def __init__(
        self,
        password_provider: Annotated[PasswordProvider, Depends(PasslibPasswordProvider)],
        token_provider: Annotated[TokenProvider, Depends(get_token_provider)],
        otp_provider: Annotated[OtpProvider, Depends(get_otp_provider)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        self._dependencies = {
            PasswordProvider: password_provider,
            TokenProvider: token_provider,
            OtpProvider: otp_provider,
            UserRepository: user_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies
