from fastapi import HTTPException, status

from ...application.providers import OAuth2Provider, TokenProvider
from ...application.dtos import CurrentUserDto
from ...domain.repositories import UserRepository
from typing import override


class CurrentUserProvider(OAuth2Provider):
    def __init__(
        self,
        token: str,
        token_provider: TokenProvider,
        user_repository: UserRepository,
    ):
        self._token: str = token
        self._token_provider: TokenProvider = token_provider
        self._user_repository: UserRepository = user_repository

    @override
    async def get_account(self) -> str:
        return self._token_provider.decode_access_token(self._token)

    @override
    async def get_current_user(self) -> CurrentUserDto:
        account = await self.get_account()
        user = await self._user_repository.get_by_account(account)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid account")
        return CurrentUserDto(
            id=user.id,
            account=user.account,
            name=user.profile.name,
            email=user.profile.email,
            two_factor_secret=user.two_factor.secret,
            permissions=user.permissions,
            is_verified=user.is_verified,
            first_login=user.first_login,
        )
