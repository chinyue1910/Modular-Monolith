from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.repositories import GenericRepository

from .entities import Gateway, Node, Plant, Tag, User
from .value_objects import GatewayId, NodeId, PlantId, TagId, UserId, TenantId


class PlantRepository(GenericRepository[PlantId, Plant], ABC):
    @abstractmethod
    async def get_by_plant_uid(self, plant_uid: str, skip_filter: bool = False) -> Plant | None:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        entity_id: UserId,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
    ) -> list[Plant]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        entity_id: UserId,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
    ) -> tuple[int, list[Plant]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self,
        entity_id: UserId,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[Plant] | tuple[int, list[Plant]]:
        raise NotImplementedError()


class GatewayRepository(GenericRepository[GatewayId, Gateway], ABC): ...


class NodeRepository(GenericRepository[NodeId, Node], ABC): ...


class TagRepository(GenericRepository[TagId, Tag], ABC): ...


class UserRepository(GenericRepository[UserId, User], ABC):
    @abstractmethod
    async def get_by_tenant_id(
        self, entity_id: TenantId | None, skip_filter: bool = False
    ) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_role_plant_id(
        self, entity_id: PlantId, skip_filter: bool = False
    ) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_descendants(
        self,
        entity_id: UserId,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[User]:
        raise NotImplementedError()
