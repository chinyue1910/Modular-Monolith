from abc import ABC, abstractmethod
from typing import overload, Literal
from datetime import datetime

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import WorkOrder, Plant, MaintenanceRule, User, InstantCache
from .value_objects import MaintenanceRuleStatus, WorkOrderStatus, WorkOrderType


class UserRepository(GenericRepository[User], ABC): ...


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[Plant]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_device_id(self, device_id: GenericUUID) -> Plant | None:
        raise NotImplementedError()


class WorkOrderRepository(GenericRepository[WorkOrder], ABC):
    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrder]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrder]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrder] | tuple[int, list[WorkOrder]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: None = None,
        size: None = None,
    ) -> list[WorkOrder]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[WorkOrder]]: ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        is_completed: bool | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[WorkOrder] | tuple[int, list[WorkOrder]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_maintenance_rule_id(self, maintenance_rule_id: GenericUUID) -> list[WorkOrder]:
        raise NotImplementedError()


class MaintenanceRuleRepository(GenericRepository["MaintenanceRule"], ABC):
    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt", None] = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintenanceRule]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt", None] = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintenanceRule]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt", None] = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintenanceRule] | tuple[int, list[MaintenanceRule]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt", None] = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintenanceRule]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt", None] = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintenanceRule]]: ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        status: MaintenanceRuleStatus | None = None,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", "cancelled_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt", None] = None,
        cancelled_work_orders: int | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintenanceRule] | tuple[int, list[MaintenanceRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_active_run_hour_rules(self, sensor_tag_id: GenericUUID) -> list[MaintenanceRule]:
        raise NotImplementedError()


class InstantCacheRepository(GenericRepository["InstantCache"], ABC):
    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[InstantCache]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[InstantCache]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[InstantCache] | tuple[int, list[InstantCache]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[InstantCache]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[InstantCache]]: ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        work_order_type: WorkOrderType | None = None,
        status: list[WorkOrderStatus] | None = None,
        date_filter_type: Literal["dispatched_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[InstantCache] | tuple[int, list[InstantCache]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_maintenance_rule_recurrence_at(
        self, maintenance_rule_id: GenericUUID, recurrence_at: datetime, skip_filter: bool = False
    ) -> InstantCache | None:
        raise NotImplementedError()
