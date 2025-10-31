from src.seedwork.domain.repositories import GenericRepository
from .entities import LineBot, Plant, RichMenu
from typing import overload
from abc import ABC, abstractmethod
from src.seedwork.domain.value_objects import GenericUUID


class LineBotRepository(GenericRepository[LineBot], ABC):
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


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[Plant]:
        raise NotImplementedError()


class RichMenuRepository(GenericRepository[RichMenu], ABC): ...
