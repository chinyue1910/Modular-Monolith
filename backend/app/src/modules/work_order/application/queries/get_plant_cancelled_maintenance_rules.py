from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import MaintenanceRuleStatus
from ..assemblers import MaintenanceRuleAssembler
from ..dtos import MaintenanceRuleDto


@dataclass(kw_only=True)
class GetPlantCancelledMaintenanceRulesQuery(Query[list[MaintenanceRuleDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    device_ids: list[GenericUUID] | None = field(
        default=None, metadata={"description": "設備 ID 列表"}
    )
    created_by_ids: list[GenericUUID] | None = field(
        default=None, metadata={"description": "建立者 ID 列表"}
    )
    start_datetime: datetime | None = field(default=None, metadata={"description": "開始日期"})
    end_datetime: datetime | None = field(default=None, metadata={"description": "結束日期"})
    recurrence_type: Literal["single", "recurring", None] = field(
        default=None, metadata={"description": "重複規則類型"}
    )
    remain_status: Literal["ongoing", "terminated", None] = field(
        default=None, metadata={"description": "剩餘狀態"}
    )
    cancelled_work_orders_operator: Literal["gt", "ge", "eq", "le", "lt", None] = field(
        default=None, metadata={"description": "關聯工單數量比較運算子"}
    )
    cancelled_work_orders: int | None = field(
        default=None, metadata={"description": "關聯工單數量"}
    )
    search: str | None = field(default=None, metadata={"description": "搜索"})

    def __post_init__(self):
        if (self.start_datetime is not None and self.end_datetime is not None) and (
            self.start_datetime > self.end_datetime
        ):
            raise ValueError("start_datetime cannot be later than end_datetime")


@work_order_module.add_query_handler(GetPlantCancelledMaintenanceRulesQuery)
async def get_plant_cancelled_maintenance_rules(
    query: GetPlantCancelledMaintenanceRulesQuery,
    pagination: PaginationQuery | None,
    oauth2_provider: OAuth2Provider,
    maintenance_rule_repository: MaintenanceRuleRepository,
    access_policy_service: AccessPolicyService,
    maintenance_rule_assembler: MaintenanceRuleAssembler,
) -> list[MaintenanceRuleDto] | tuple[int, list[MaintenanceRuleDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        maintenance_rules = (
            await maintenance_rule_repository.get_by_plant_id(
                plant_id=query.plant_id,
                status=MaintenanceRuleStatus.cancelled,
                device_ids=query.device_ids,
                created_by_ids=query.created_by_ids,
                date_filter_type="cancelled_at",
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                recurrence_type=query.recurrence_type,
                remain_status=query.remain_status,
                cancelled_work_orders_operator=query.cancelled_work_orders_operator,
                cancelled_work_orders=query.cancelled_work_orders,
                search=query.search,
            )
            if query.plant_id
            else await maintenance_rule_repository.get_by_user_id(
                user_id=current_user.id,
                status=MaintenanceRuleStatus.cancelled,
                device_ids=query.device_ids,
                created_by_ids=query.created_by_ids,
                date_filter_type="cancelled_at",
                start_datetime=query.start_datetime,
                end_datetime=query.end_datetime,
                recurrence_type=query.recurrence_type,
                remain_status=query.remain_status,
                cancelled_work_orders_operator=query.cancelled_work_orders_operator,
                cancelled_work_orders=query.cancelled_work_orders,
                search=query.search,
            )
        )
        return [
            await maintenance_rule_assembler.to_dto(maintenance_rule)
            for maintenance_rule in maintenance_rules
        ]

    total, maintenance_rules = (
        await maintenance_rule_repository.get_by_plant_id(
            plant_id=query.plant_id,
            status=MaintenanceRuleStatus.cancelled,
            device_ids=query.device_ids,
            created_by_ids=query.created_by_ids,
            date_filter_type="cancelled_at",
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            recurrence_type=query.recurrence_type,
            remain_status=query.remain_status,
            cancelled_work_orders_operator=query.cancelled_work_orders_operator,
            cancelled_work_orders=query.cancelled_work_orders,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await maintenance_rule_repository.get_by_user_id(
            user_id=current_user.id,
            status=MaintenanceRuleStatus.cancelled,
            device_ids=query.device_ids,
            created_by_ids=query.created_by_ids,
            date_filter_type="cancelled_at",
            start_datetime=query.start_datetime,
            end_datetime=query.end_datetime,
            recurrence_type=query.recurrence_type,
            remain_status=query.remain_status,
            cancelled_work_orders_operator=query.cancelled_work_orders_operator,
            cancelled_work_orders=query.cancelled_work_orders,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
    )
    return (
        total,
        [
            await maintenance_rule_assembler.to_dto(maintenance_rule)
            for maintenance_rule in maintenance_rules
        ],
    )
