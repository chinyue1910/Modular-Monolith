from dataclasses import dataclass, field
from typing import Literal

from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import MaintenanceRuleStatus, WorkOrderStatus
from ..dtos import CancelledMaintenanceRuleDto, CancelledWorkOrderDto


@dataclass(kw_only=True)
class GetMaintenanceRuleCancelledInfoQuery(Query[CancelledMaintenanceRuleDto]):
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})


@work_order_module.register_handler(GetMaintenanceRuleCancelledInfoQuery)
async def get_maintenance_rule_cancelled_info(
    query: GetMaintenanceRuleCancelledInfoQuery,
    access_policy_service: AccessPolicyService,
    work_order_repository: WorkOrderRepository,
    current_user: CurrentUser,
) -> CancelledMaintenanceRuleDto:
    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=query.maintenance_rule_id, current_user_id=current_user.id
    )
    work_orders = await work_order_repository.get_by_maintenance_rule_id(
        maintenance_rule_id=query.maintenance_rule_id
    )

    cancelled_work_orders = [
        work_order for work_order in work_orders if work_order.status == WorkOrderStatus.cancelled
    ]

    remain_status: Literal["ongoing", "terminated"] | None
    match maintenance_rule.status:
        case MaintenanceRuleStatus.approved:
            remain_status = (
                "terminated"
                if maintenance_rule.check_finished(occurrences=len(work_orders))
                else "ongoing"
            )
        case MaintenanceRuleStatus.cancelled:
            remain_status = "terminated"
        case _:
            remain_status = None

    if remain_status == "terminated" and len(cancelled_work_orders) != len(work_orders):
        remain_status = "ongoing"

    return CancelledMaintenanceRuleDto(
        id=maintenance_rule.id,
        title=maintenance_rule.info.title,
        recurrence_type=maintenance_rule.recurrence_rule.type
        if maintenance_rule.recurrence_rule
        else None,
        remain_status=remain_status,
        cancelled_at=maintenance_rule.review_life_cycle.cancelled_at,
        canceller=maintenance_rule.cancelled_event.trigger_name
        if maintenance_rule.cancelled_event
        else None,
        cancelled_message=maintenance_rule.review_life_cycle.cancelled_message,
        cancelled_work_orders=[
            CancelledWorkOrderDto(
                id=work_order.id,
                device_name=work_order.device.name,
                dispatched_at=work_order.process_life_cycle.dispatched_at,
                cancelled_at=work_order.process_life_cycle.cancelled_at,
                canceller=work_order.cancelled_event.trigger_name
                if work_order.cancelled_event
                else None,
                cancelled_message=work_order.process_life_cycle.cancelled_message,
            )
            for work_order in cancelled_work_orders
        ],
    )
