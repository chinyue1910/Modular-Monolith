from dataclasses import dataclass, field
from datetime import date

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import MaintainRuleRepository
from ...domain.services import AccessPolicyService
from ..assemblers import MaintainRuleAssembler
from ..dtos import MaintainRuleDto
from typing import Literal


@dataclass(kw_only=True)
class GetPlantCancelledMaintainRulesQuery(Query[list[MaintainRuleDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    device_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "設備 ID 列表"}
    )
    created_by_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "建立者 ID 列表"}
    )
    start_date: date | None = field(default=None, metadata={"description": "開始日期"})
    end_date: date | None = field(default=None, metadata={"description": "結束日期"})
    recurrence_type: Literal["single", "recurring", None] = field(
        default=None, metadata={"description": "重複規則類型"}
    )
    remain_status: Literal["ongoing", "terminated", None] = field(
        default=None, metadata={"description": "剩餘狀態"}
    )
    cancelled_work_orders: int | None = field(
        default=None, metadata={"description": "關聯工單數量"}
    )

    def __post_init__(self):
        if (self.start_date is not None and self.end_date is not None) and (
            self.start_date > self.end_date
        ):
            raise ValueError("start_date cannot be later than end_date")

        if (self.start_date is None) != (self.end_date is None):
            raise ValueError("start_date and end_date should be both provided or both None")


@work_order_module.add_query_handler(GetPlantCancelledMaintainRulesQuery)
async def get_plant_cancelled_maintain_rules(
    query: GetPlantCancelledMaintainRulesQuery,
    pagination: PaginationQuery | None,
    oauth2_provider: OAuth2Provider,
    maintain_rule_repository: MaintainRuleRepository,
    access_policy_service: AccessPolicyService,
    maintain_rule_assembler: MaintainRuleAssembler,
) -> list[MaintainRuleDto] | tuple[int, list[MaintainRuleDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        maintain_rules = (
            await maintain_rule_repository.get_cancelled_by_plant_id(
                plant_id=query.plant_id,
                device_ids=query.device_ids,
                created_by_ids=query.created_by_ids,
                start_date=query.start_date,
                end_date=query.end_date,
                recurrence_type=query.recurrence_type,
                remain_status=query.remain_status,
                cancelled_work_orders=query.cancelled_work_orders,
            )
            if query.plant_id
            else await maintain_rule_repository.get_cancelled_by_user_id(
                user_id=current_user.id,
                device_ids=query.device_ids,
                created_by_ids=query.created_by_ids,
                start_date=query.start_date,
                end_date=query.end_date,
                recurrence_type=query.recurrence_type,
                remain_status=query.remain_status,
                cancelled_work_orders=query.cancelled_work_orders,
            )
        )
        return [
            await maintain_rule_assembler.to_dto(maintain_rule) for maintain_rule in maintain_rules
        ]

    total, maintain_rules = (
        await maintain_rule_repository.get_cancelled_by_plant_id(
            plant_id=query.plant_id,
            device_ids=query.device_ids,
            created_by_ids=query.created_by_ids,
            start_date=query.start_date,
            end_date=query.end_date,
            recurrence_type=query.recurrence_type,
            remain_status=query.remain_status,
            cancelled_work_orders=query.cancelled_work_orders,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await maintain_rule_repository.get_cancelled_by_user_id(
            user_id=current_user.id,
            device_ids=query.device_ids,
            created_by_ids=query.created_by_ids,
            start_date=query.start_date,
            end_date=query.end_date,
            recurrence_type=query.recurrence_type,
            remain_status=query.remain_status,
            cancelled_work_orders=query.cancelled_work_orders,
            page=pagination.page,
            size=pagination.size,
        )
    )
    return (
        total,
        [await maintain_rule_assembler.to_dto(maintain_rule) for maintain_rule in maintain_rules],
    )
