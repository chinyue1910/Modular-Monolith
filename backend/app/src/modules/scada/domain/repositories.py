from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.repositories import GenericRepository

from .entities import Scada, User
from src.modules.authentication.domain.value_objects import GenericUUID


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_descendants(self, user_id: GenericUUID) -> list[User]:
        raise NotImplementedError()


class ScadaRepository(GenericRepository[Scada], ABC):
    @overload
    async def get_by_plant_id(
        self, entity_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Scada]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, entity_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Scada]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self, entity_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Scada] | tuple[int, list[Scada]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, entity_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Scada]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, entity_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Scada]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, entity_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Scada] | tuple[int, list[Scada]]:
        raise NotImplementedError()
