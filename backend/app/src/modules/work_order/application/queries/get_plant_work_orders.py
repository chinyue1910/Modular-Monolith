from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal, cast

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import WorkOrderStatus, WorkOrderType
from ..assemblers import WorkOrderAssembler
from ..dtos import WorkOrderDto
from ..services import InstantCacheService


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


@work_order_module.add_query_handler(GetPlantWorkOrdersQuery)
async def get_plant_work_orders(
    query: GetPlantWorkOrdersQuery,
    pagination: PaginationQuery | None,
    oauth2_provider: OAuth2Provider,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
    work_order_assembler: WorkOrderAssembler,
    instant_cache_service: InstantCacheService,
) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    cache_status: list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]] | None = None

    if query.status is not None:
        cache_status = cast(
            list[Literal[WorkOrderStatus.scheduled, WorkOrderStatus.pending]],
            list(set(query.status) & {WorkOrderStatus.scheduled, WorkOrderStatus.pending}),
        )

    if pagination is None:
        instant_work_orders = (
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
                user_id=current_user.id,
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
            query.date_filter_type
            and query.date_filter_type == "expect_completed_at"
            or query.is_completed is not None
        ):
            return [
                await work_order_assembler.to_dto(work_order) for work_order in instant_work_orders
            ]

        cache_work_orders = (
            await instant_cache_service.get_by_plant_id(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                status=cache_status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
            )
            if query.plant_id
            else await instant_cache_service.get_by_user_id(
                user_id=current_user.id,
                work_order_type=query.work_order_type,
                status=cache_status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
            )
        )

        return [
            await work_order_assembler.to_dto(work_order) for work_order in instant_work_orders
        ] + cache_work_orders

    total, instant_work_orders = (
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
            user_id=current_user.id,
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
            [await work_order_assembler.to_dto(work_order) for work_order in instant_work_orders],
        )

    if total == 0:
        cache_total, cache_work_orders = (
            await instant_cache_service.get_by_plant_id(
                plant_id=query.plant_id,
                work_order_type=query.work_order_type,
                status=cache_status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                page=pagination.page,
                size=pagination.size,
            )
            if query.plant_id
            else await instant_cache_service.get_by_user_id(
                user_id=current_user.id,
                work_order_type=query.work_order_type,
                status=cache_status,
                date_filter_type=query.date_filter_type,
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                search=query.search,
                page=pagination.page,
                size=pagination.size,
            )
        )

        return cache_total, cache_work_orders

    cache_work_orders = (
        await instant_cache_service.get_by_plant_id(
            plant_id=query.plant_id,
            status=cache_status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
        )
        if query.plant_id
        else await instant_cache_service.get_by_user_id(
            user_id=current_user.id,
            status=cache_status,
            date_filter_type=query.date_filter_type,
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            search=query.search,
        )
    )

    # cache_work_orders 補足該分頁不足的數量
    return (
        total + len(cache_work_orders),
        [await work_order_assembler.to_dto(work_order) for work_order in instant_work_orders]
        + cache_work_orders[
            max(0, (pagination.size - 1) * pagination.page - total) : max(
                0, (pagination.size - 1) * pagination.page - total
            )
            + pagination.size
            - len(instant_work_orders)
        ],
    )
