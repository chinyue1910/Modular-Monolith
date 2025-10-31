from abc import ABC, abstractmethod

from src.seedwork.domain.repositories import GenericRepository

from .entities import User


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_by_account(self, account: str, skip_filter: bool = False) -> User | None:
        raise NotImplementedError()
