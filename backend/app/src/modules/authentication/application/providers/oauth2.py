from abc import ABC, abstractmethod

from ..dtos import CurrentUserDto


class OAuth2Provider(ABC):
    @abstractmethod
    async def get_account(self) -> str:
        raise NotImplementedError()

    @abstractmethod
    async def get_current_user(self) -> CurrentUserDto:
        raise NotImplementedError()
