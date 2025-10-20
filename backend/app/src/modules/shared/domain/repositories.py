from abc import ABC, abstractmethod

from src.seedwork.domain.repositories import GenericRepository

from .entities import User
from .value_objects import UserId


class UserRepository(GenericRepository[UserId, User], ABC):
    @abstractmethod
    async def get_by_account(self, account: str) -> User | None:
        raise NotImplementedError()
