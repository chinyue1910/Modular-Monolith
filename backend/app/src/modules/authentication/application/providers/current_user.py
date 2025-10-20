from abc import ABC, abstractmethod
from ...domain.entities import User


class CurrentUserProvider(ABC):
    @abstractmethod
    async def get_current_user(self) -> User:
        raise NotImplementedError()
