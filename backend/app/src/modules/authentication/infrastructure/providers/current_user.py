from fastapi import HTTPException, status

from ...application.providers import OAuth2Provider, TokenProvider
from ...domain.entities import User
from ...domain.repositories import UserRepository


class CurrentUserProvider(OAuth2Provider):
    def __init__(
        self,
        token: str,
        token_provider: TokenProvider,
        user_repository: UserRepository,
    ):
        self._token = token
        self._token_provider = token_provider
        self._user_repository = user_repository

    async def get_account(self) -> str:
        return self._token_provider.decode_access_token(self._token)

    async def get_current_user(self) -> User:
        account = await self.get_account()
        user = await self._user_repository.get_by_account(account)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid account")
        return user
