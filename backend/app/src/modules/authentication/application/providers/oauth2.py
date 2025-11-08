from abc import ABC, abstractmethod

from ...domain.entities import User


class OAuth2Provider(ABC):
    @abstractmethod
    async def get_account(self) -> str:
        raise NotImplementedError()

    @abstractmethod
    async def get_current_user(self) -> User:
        raise NotImplementedError()
