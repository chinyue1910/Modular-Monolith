from abc import ABC, abstractmethod
from typing import overload, Literal
from datetime import datetime

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import WorkOrder, Plant, MaintainRule
from .value_objects import WorkOrderStatus


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[Plant]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_device_id(self, device_id: GenericUUID) -> Plant | None:
        raise NotImplementedError()


class WorkOrderRepository(GenericRepository[WorkOrder], ABC):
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
    ) -> list[WorkOrder]:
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
    ) -> tuple[int, list[WorkOrder]]:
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
    ) -> list[WorkOrder] | tuple[int, list[WorkOrder]]:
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
    ) -> list[WorkOrder]:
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
    ) -> tuple[int, list[WorkOrder]]:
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
    ) -> list[WorkOrder] | tuple[int, list[WorkOrder]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_maintain_rule_id(
        self,
        maintain_rule_id: GenericUUID,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
    ) -> list[WorkOrder]:
        raise NotImplementedError()


class MaintainRuleRepository(GenericRepository["MaintainRule"], ABC):
    @abstractmethod
    async def get_by_work_order_id(self, work_order_id: GenericUUID) -> MaintainRule | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_under_review_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_under_review_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_under_review_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_under_review_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_under_review_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_under_review_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_rejected_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_rejected_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_rejected_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_rejected_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_rejected_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_rejected_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_draft_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_draft_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_draft_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_draft_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_draft_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_draft_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        review_filter_type: Literal["overdue", "normal", None] = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_approved_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_approved_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_approved_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_approved_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_approved_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_approved_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        date_filter_type: Literal["created_at", "reviewed_at", None] = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_cancelled_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders: int | None = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_cancelled_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders: int | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_cancelled_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders: int | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_cancelled_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders: int | None = None,
        page: None = None,
        size: None = None,
    ) -> list[MaintainRule]:
        raise NotImplementedError()

    @overload
    @abstractmethod
    async def get_cancelled_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders: int | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[MaintainRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_cancelled_by_user_id(
        self,
        user_id: GenericUUID,
        device_ids: list[GenericUUID] | None = None,
        created_by_ids: list[GenericUUID] | None = None,
        start_datetime: datetime | None = None,
        end_datetime: datetime | None = None,
        recurrence_type: Literal["single", "recurring", None] = None,
        remain_status: Literal["ongoing", "terminated", None] = None,
        cancelled_work_orders: int | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[MaintainRule] | tuple[int, list[MaintainRule]]:
        raise NotImplementedError()
