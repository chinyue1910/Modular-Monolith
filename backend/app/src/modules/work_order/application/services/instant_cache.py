from abc import ABC, abstractmethod
from ..dtos import WorkOrderInstantCacheDto
from src.seedwork.domain.value_objects import GenericUUID
from datetime import date
from typing import overload


class InstantCacheService(ABC):
    @overload
    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        start_date: date | None = None,
        end_date: date | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderInstantCacheDto]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        start_date: date | None = None,
        end_date: date | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderInstantCacheDto]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        start_date: date | None = None,
        end_date: date | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderInstantCacheDto] | tuple[int, list[WorkOrderInstantCacheDto]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        start_date: date | None = None,
        end_date: date | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderInstantCacheDto]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        start_date: date | None = None,
        end_date: date | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderInstantCacheDto]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        start_date: date | None = None,
        end_date: date | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderInstantCacheDto] | tuple[int, list[WorkOrderInstantCacheDto]]:
        raise NotImplementedError()

    @abstractmethod
    async def add(self) -> None:
        raise NotImplementedError()
