from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import MaintenanceRuleStatus
from ..assemblers import MaintenanceRuleAssembler
from ..dtos import MaintenanceRuleDto


@dataclass(kw_only=True)
class GetPlantRejectedMaintenanceRulesQuery(Query[list[MaintenanceRuleDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    device_ids: list[GenericUUID] | None = field(
        default=None, metadata={"description": "設備 ID 列表"}
    )
    created_by_ids: list[GenericUUID] | None = field(
        default=None, metadata={"description": "建立者 ID 列表"}
    )
    date_filter_type: Literal["created_at", "reviewed_at"] | None = field(
        default=None, metadata={"description": "日期過濾類型"}
    )
    start_at: datetime | None = field(default=None, metadata={"description": "開始日期"})
    end_at: datetime | None = field(default=None, metadata={"description": "結束日期"})
    review_filter_type: Literal["overdue", "normal"] | None = field(
        default=None, metadata={"description": "審核過濾類型"}
    )
    recurrence_type: Literal["single", "recurring"] | None = field(
        default=None, metadata={"description": "重複規則類型"}
    )
    search: str | None = field(default=None, metadata={"description": "搜索"})

    def __post_init__(self):
        if self.date_filter_type and (self.start_at is None or self.end_at is None):
            raise ValueError(
                "When date_filter_type is provided, both start_at and end_at must be provided"
            )

        if (self.start_at is not None and self.end_at is not None) and (
            self.start_at > self.end_at
        ):
            raise ValueError("start_at cannot be later than end_at")


@work_order_module.register_handler(GetPlantRejectedMaintenanceRulesQuery)
async def get_plant_rejected_maintenance_rules(
    query: GetPlantRejectedMaintenanceRulesQuery,
    pagination: PaginationQuery | None,
    maintenance_rule_repository: MaintenanceRuleRepository,
    access_policy_service: AccessPolicyService,
    maintenance_rule_assembler: MaintenanceRuleAssembler,
    current_user: CurrentUser,
) -> list[MaintenanceRuleDto] | tuple[int, list[MaintenanceRuleDto]]:
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        maintenance_rules = (
            await maintenance_rule_repository.get_by_plant_id(
                plant_id=query.plant_id,
                status=MaintenanceRuleStatus.rejected,
                device_ids=query.device_ids,
                created_by_ids=query.created_by_ids,
                date_filter_type=query.date_filter_type,
                start_at=query.start_at,
                end_at=query.end_at,
                review_filter_type=query.review_filter_type,
                recurrence_type=query.recurrence_type,
                search=query.search,
            )
            if query.plant_id
            else await maintenance_rule_repository.get_by_user_id(
                user_id=current_user.id,
                status=MaintenanceRuleStatus.rejected,
                device_ids=query.device_ids,
                created_by_ids=query.created_by_ids,
                date_filter_type=query.date_filter_type,
                start_at=query.start_at,
                end_at=query.end_at,
                review_filter_type=query.review_filter_type,
                recurrence_type=query.recurrence_type,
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
            status=MaintenanceRuleStatus.rejected,
            device_ids=query.device_ids,
            created_by_ids=query.created_by_ids,
            date_filter_type=query.date_filter_type,
            start_at=query.start_at,
            end_at=query.end_at,
            review_filter_type=query.review_filter_type,
            recurrence_type=query.recurrence_type,
            search=query.search,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await maintenance_rule_repository.get_by_user_id(
            user_id=current_user.id,
            status=MaintenanceRuleStatus.rejected,
            device_ids=query.device_ids,
            created_by_ids=query.created_by_ids,
            date_filter_type=query.date_filter_type,
            start_at=query.start_at,
            end_at=query.end_at,
            review_filter_type=query.review_filter_type,
            recurrence_type=query.recurrence_type,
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
