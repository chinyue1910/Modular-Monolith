from abc import ABC, abstractmethod
from typing import Generic, TypeVar, overload

from .entities import Entity as DomainEntity
from .value_objects import GenericUUID

TEntity = TypeVar("TEntity", bound=DomainEntity)


class GenericRepository(Generic[TEntity], ABC):
    """An interface for a generic repository"""

    @abstractmethod
    async def get_by_id(self, entity_id: GenericUUID) -> TEntity | None:
        raise NotImplementedError()

    @overload
    async def get_all(self, page: None = None, size: None = None) -> list[TEntity]:
        raise NotImplementedError()

    @overload
    async def get_all(self, page: int = 1, size: int = 10) -> tuple[int, list[TEntity]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_all(
        self, page: int | None = None, size: int | None = None
    ) -> list[TEntity] | tuple[int, list[TEntity]]:
        raise NotImplementedError()

    @abstractmethod
    async def add(self, entity: TEntity):
        raise NotImplementedError()

    @abstractmethod
    async def persist(self, entity: TEntity):
        raise NotImplementedError()

    @abstractmethod
    async def persist_all(self):
        raise NotImplementedError()

    @abstractmethod
    async def collect_events(self):
        raise NotImplementedError()

    @abstractmethod
    async def remove(self, entity: TEntity):
        raise NotImplementedError()

    @abstractmethod
    async def restore(self, entity: TEntity):
        raise NotImplementedError()
