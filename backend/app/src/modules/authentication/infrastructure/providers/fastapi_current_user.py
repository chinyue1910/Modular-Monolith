from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from ...application.providers import CurrentUserProvider, TokenProvider
from ...domain.entities import User
from ...domain.repositories import UserRepository
from ..repositories import SqlAlchemyUserRepository
from .jwt_token import JwtTokenProvider


class FastAPICurrentUserProvider(CurrentUserProvider):
    def __init__(
        self,
        token: Annotated[str, Depends(OAuth2PasswordBearer)],
        token_provider: Annotated[TokenProvider, Depends(JwtTokenProvider)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        self._token = token
        self._token_provider = token_provider
        self._user_repository = user_repository

    async def get_current_user(self) -> User:
        account = self._token_provider.decode_access_token(self._token)
        user = await self._user_repository.get_by_account(account)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid account")
        return user
