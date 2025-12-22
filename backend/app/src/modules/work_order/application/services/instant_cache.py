from abc import ABC, abstractmethod
from datetime import datetime
from typing import overload, Literal

from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import WorkOrder
from ...domain.repositories import WorkOrderRepository
from ...domain.value_objects import WorkOrderStatus, WorkOrderType
from ..dtos import WorkOrderDto


class InstantCacheService(ABC):
    def __init__(self, work_order_repository: WorkOrderRepository) -> None:
        self._work_order_repository: WorkOrderRepository = work_order_repository

    @abstractmethod
    async def can_access_work_order_cached(
        self, cache_work_order_id: GenericUUID, current_user_id: GenericUUID
    ) -> WorkOrderDto:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderDto]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderDto]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrderDto]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrderDto]]: ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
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
        maintenance_rule_id: GenericUUID,
        recurrence_at: datetime,
        dispatched_at: datetime,
        device_id: GenericUUID,
        info: str,
        remark: str | None = None,
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def update(
        self,
        maintenance_rule_id: GenericUUID,
        recurrence_at: datetime,
        dispatched_at: datetime,
        device_id: GenericUUID,
        info: str,
        remark: str | None = None,
    ) -> None:
        raise NotImplementedError()

    async def is_cached(self, work_order_id: GenericUUID, current_user_id: GenericUUID) -> bool:
        work_order = await self._work_order_repository.get_by_id(work_order_id)
        if work_order is not None:
            return False

        try:
            _ = await self.can_access_work_order_cached(work_order_id, current_user_id)
        except ApplicationException:
            return False

        raise ApplicationException("Work order not found", 404)

    @abstractmethod
    async def materialized(
        self, cache_work_order_id: GenericUUID, current_user_id: GenericUUID
    ) -> WorkOrder:
        raise NotImplementedError()
