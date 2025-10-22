from abc import ABC, abstractmethod

from src.seedwork.domain.repositories import GenericRepository

from .entities import User


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_by_account(self, account: str) -> User | None:
        raise NotImplementedError()
