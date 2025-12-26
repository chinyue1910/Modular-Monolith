from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import LineBot, User


class LineBotRepository(GenericRepository[LineBot], ABC):
    @abstractmethod
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[LineBot]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[LineBot]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[LineBot]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[LineBot] | tuple[int, list[LineBot]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_channel_id(self, channel_id: str) -> LineBot | None:
        raise NotImplementedError()


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_by_account(self, account: str) -> User | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_two_factor_secret(self, secret: str) -> User | None:
        raise NotImplementedError()
