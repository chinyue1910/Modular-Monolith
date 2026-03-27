from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.domain.repositories import GenericRepository

from .entities import Role, User


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_by_account(self, account: str, skip_filter: bool = False) -> User | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_creator_by_plant_id(self, plant_id: GenericUUID) -> User | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_creator_by_scada_id(self, scada_id: GenericUUID) -> User | None:
        raise NotImplementedError()

    @overload
    async def get_descendants(
        self,
        user_id: GenericUUID,
        plant_id: GenericUUID | None = None,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[User]: ...

    @overload
    async def get_descendants(
        self,
        user_id: GenericUUID,
        plant_id: GenericUUID | None = None,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> tuple[int, list[User]]: ...

    @abstractmethod
    async def get_descendants(
        self,
        user_id: GenericUUID,
        plant_id: GenericUUID | None = None,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[User] | tuple[int, list[User]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_role_id(self, role_id: GenericUUID) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_creator_id(self, user_id: GenericUUID) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[User]:
        raise NotImplementedError()

    @abstractmethod
    async def get_ancestors(
        self, user_id: GenericUUID, skip_filter: bool = False, include_self: bool = False
    ) -> list[User]:
        raise NotImplementedError()


class RoleRepository(GenericRepository[Role], ABC):
    @overload
    async def get_by_creator_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Role]:
        raise NotImplementedError()

    @overload
    async def get_by_creator_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Role]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_creator_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Role] | tuple[int, list[Role]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[Role]:
        raise NotImplementedError()
