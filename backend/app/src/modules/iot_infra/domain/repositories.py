from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Gateway, Node, Plant, Scada, Tag, User, ScadaModule


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_plant_uid(self, plant_uid: str, skip_filter: bool = False) -> Plant | None:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
    ) -> list[Plant]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
    ) -> tuple[int, list[Plant]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[Plant] | tuple[int, list[Plant]]:
        raise NotImplementedError()


class GatewayRepository(GenericRepository[Gateway], ABC):
    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Gateway]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Gateway] | tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Gateway]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Gateway] | tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_client_id(self, client_id: str) -> Gateway | None:
        raise NotImplementedError()


class NodeRepository(GenericRepository[Node], ABC):
    @abstractmethod
    async def get_ancestors(
        self, node_id: GenericUUID, include_self: bool = False
    ) -> list[Node]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Node]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Node]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Node] | tuple[int, list[Node]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Node]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Node]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Node] | tuple[int, list[Node]]:
        raise NotImplementedError()


class TagRepository(GenericRepository[Tag], ABC):
    @overload
    async def get_by_plant_uid(
        self, plant_uid: str, page: None = None, size: None = None
    ) -> list[Tag]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_uid(
        self, plant_uid: str, page: int = 1, size: int = 10
    ) -> tuple[int, list[Tag]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_uid(
        self, plant_uid: str, page: int | None = None, size: int | None = None
    ) -> list[Tag] | tuple[int, list[Tag]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Tag]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Tag]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Tag] | tuple[int, list[Tag]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_topic(self, topic: str) -> Tag | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[Tag]:
        raise NotImplementedError()


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_by_tenant_id(
        self, tenant_id: GenericUUID | None, skip_filter: bool = False
    ) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(self, plant_id: GenericUUID, skip_filter: bool = False) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_descendants(
        self,
        user_id: GenericUUID,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[User]:
        raise NotImplementedError()


class ScadaRepository(GenericRepository[Scada], ABC):
    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Scada]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Scada]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Scada] | tuple[int, list[Scada]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Scada]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Scada]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Scada] | tuple[int, list[Scada]]:
        raise NotImplementedError()


class ScadaModuleRepository(GenericRepository[ScadaModule], ABC): ...
