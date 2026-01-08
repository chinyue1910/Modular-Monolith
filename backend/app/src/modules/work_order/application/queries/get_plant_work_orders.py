from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository, MaintenanceRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import WorkOrderStatus, WorkOrderType
from ..assemblers import WorkOrderAssembler
from ..dtos import WorkOrderDto


@dataclass(kw_only=True)
class GetPlantWorkOrdersQuery(Query[list[WorkOrderDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    work_order_type: WorkOrderType | None = field(
        default=None, metadata={"description": "工單類型"}
    )
    status: list[WorkOrderStatus] | None = field(
        default_factory=lambda: [
            WorkOrderStatus.scheduled,
            WorkOrderStatus.pending,
            WorkOrderStatus.in_progress,
            WorkOrderStatus.completed,
            WorkOrderStatus.cancelled,
        ],
        metadata={"description": "工單狀態"},
    )
    date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = field(
        default="dispatched_at", metadata={"description": "日期過濾類型"}
    )
    start_date: date | None = field(default=None, metadata={"description": "開始日期"})
    end_date: date | None = field(default=None, metadata={"description": "結束日期"})
    start_datetime: datetime | None = field(
        default=None, init=False, metadata={"description": "開始時間"}
    )
    end_datetime: datetime | None = field(
        default=None, init=False, metadata={"description": "結束時間"}
    )
    is_completed: bool | None = field(default=None, metadata={"description": "是否完成"})
    search: str | None = field(default=None, metadata={"description": "搜索"})

    def __post_init__(self):
        if self.date_filter_type and (self.start_date is None or self.end_date is None):
            raise ValueError(
                "When date_filter_type is provided, both start_date and end_date must be provided"
            )

        if (self.start_date is not None and self.end_date is not None) and (
            self.start_date > self.end_date
        ):
            raise ValueError("start_date cannot be later than end_date")

        if self.start_date:
            self.start_datetime = datetime.combine(self.start_date, datetime.min.time())

        if self.end_date:
            self.end_datetime = datetime.combine(self.end_date, datetime.max.time())


def _get_virtual_work_orders(
    maintenance_rule_repository: MaintenanceRuleRepository,
    start_datetime: datetime,
    end_datetime: datetime,
) -> list[WorkOrderDto]:
    maintenance_rules = maintenance_rule_repository.get_by_virtual_work_order_in_range(
        start_datetime, end_datetime
    )


@work_order_module.add_query_handler(GetPlantWorkOrdersQuery)
async def get_plant_work_orders(
    query: GetPlantWorkOrdersQuery,
    pagination: PaginationQuery | None,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
    work_order_assembler: WorkOrderAssembler,
    maintenance_rule_repository: MaintenanceRuleRepository,
) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
    assert query.trigger_by_id is not None
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=query.trigger_by_id
        )

    if pagination is None:
        work_orders = (
            await work_order_repository.get_by_plant_id(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                is_completed=query.is_completed,
            )
            if query.plant_id
            else await work_order_repository.get_by_user_id(
                user_id=query.trigger_by_id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                is_completed=query.is_completed,
            )
        )

        if (
            (query.date_filter_type and query.date_filter_type == "expect_completed_at")
            or query.is_completed is not None
            or (query.status and WorkOrderStatus.scheduled not in query.status)
        ):
            return [await work_order_assembler.to_dto(work_order) for work_order in work_orders]

        instant_caches = (
            await instant_cache_repository.get_by_plant_id(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
            )
            if query.plant_id
            else await instant_cache_repository.get_by_user_id(
                user_id=query.trigger_by_id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
            )
        )

        return [await work_order_assembler.to_dto(work_order) for work_order in work_orders] + [
            await instant_cache_assembler.to_dto(instant_cache) for instant_cache in instant_caches
        ]

    total, work_orders = (
        await work_order_repository.get_by_plant_id(
            plant_id=query.plant_id,
            work_order_type=query.work_order_type,
            status=query.status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await work_order_repository.get_by_user_id(
            user_id=query.trigger_by_id,
            work_order_type=query.work_order_type,
            status=query.status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
    )

    if (
        query.date_filter_type
        and query.date_filter_type == "expect_completed_at"
        or query.is_completed is not None
    ):
        return (
            total,
            [await work_order_assembler.to_dto(work_order) for work_order in work_orders],
        )

    if total == 0:
        instant_cache_total, instant_caches = (
            await instant_cache_repository.get_by_plant_id(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                page=pagination.page,
                size=pagination.size,
            )
            if query.plant_id
            else await instant_cache_repository.get_by_user_id(
                user_id=query.trigger_by_id,
                work_order_type=query.work_order_type,
                status=query.status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                page=pagination.page,
                size=pagination.size,
            )
        )

        return instant_cache_total, [
            await instant_cache_assembler.to_dto(instant_cache) for instant_cache in instant_caches
        ]

    instant_caches = (
        await instant_cache_repository.get_by_plant_id(
            plant_id=query.plant_id,
            status=query.status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
        )
        if query.plant_id
        else await instant_cache_repository.get_by_user_id(
            user_id=query.trigger_by_id,
            status=query.status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
        )
    )

    # instant_caches 補足該分頁不足的數量
    return (
        total + len(instant_caches),
        [await work_order_assembler.to_dto(work_order) for work_order in work_orders]
        + [
            await instant_cache_assembler.to_dto(instant_cache)
            for instant_cache in instant_caches[
                max(0, (pagination.size - 1) * pagination.page - total) : max(
                    0, (pagination.size - 1) * pagination.page - total
                )
                + pagination.size
                - len(work_orders)
            ]
        ],
    )
