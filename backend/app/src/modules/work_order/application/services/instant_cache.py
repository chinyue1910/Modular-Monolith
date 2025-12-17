from abc import ABC, abstractmethod
from datetime import datetime
from typing import Literal, overload

from src.seedwork.domain.value_objects import GenericUUID

from ...domain.value_objects import WorkOrderStatus
from ..dtos import WorkOrderDto


class InstantCacheService(ABC):
    @overload
    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderDto]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderDto]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderDto]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderDto]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatch_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
        raise NotImplementedError()

    @abstractmethod
    async def add(
        self,
        maintain_rule_id: GenericUUID,
        recurrence_at: datetime,
        dispatch_at: datetime,
        device_id: GenericUUID,
        info: str,
        remark: str | None = None,
    ) -> None:
        raise NotImplementedError()
