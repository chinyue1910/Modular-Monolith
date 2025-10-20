from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Gateway, Node, Plant, Tag, User


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_plant_uid(self, plant_uid: str, skip_filter: bool = False) -> Plant | None:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        entity_id: GenericUUID,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
    ) -> list[Plant]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        entity_id: GenericUUID,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
    ) -> tuple[int, list[Plant]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self,
        entity_id: GenericUUID,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[Plant] | tuple[int, list[Plant]]:
        raise NotImplementedError()


class GatewayRepository(GenericRepository[Gateway], ABC): ...


class NodeRepository(GenericRepository[Node], ABC): ...


class TagRepository(GenericRepository[Tag], ABC): ...


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_by_tenant_id(
        self, entity_id: GenericUUID | None, skip_filter: bool = False
    ) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_role_plant_id(
        self, entity_id: GenericUUID, skip_filter: bool = False
    ) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_descendants(
        self,
        entity_id: GenericUUID,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[User]:
        raise NotImplementedError()
