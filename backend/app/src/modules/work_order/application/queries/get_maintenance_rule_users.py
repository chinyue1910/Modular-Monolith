from dataclasses import dataclass, field

from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.value_objects import MaintenanceRuleStatus
from ..dtos import MaintenanceRuleUserDto


@dataclass(kw_only=True)
class GetMaintenanceRuleUsersQuery(Query[list[MaintenanceRuleUserDto]]):
    maintenance_rule_status: MaintenanceRuleStatus = field(metadata={"description": "狀態"})


@work_order_module.add_query_handler(GetMaintenanceRuleUsersQuery)
async def get_maintenance_rule_users(
    query: GetMaintenanceRuleUsersQuery,
    maintenance_rule_repository: MaintenanceRuleRepository,
) -> list[MaintenanceRuleUserDto]:
    assert query.trigger_by_id is not None
    maintenance_rules = await maintenance_rule_repository.get_by_user_id(
        user_id=query.trigger_by_id, status=query.maintenance_rule_status
    )
    match query.maintenance_rule_status:
        case (
            MaintenanceRuleStatus.under_review
            | MaintenanceRuleStatus.draft
            | MaintenanceRuleStatus.approved
            | MaintenanceRuleStatus.rejected
        ):
            return [
                MaintenanceRuleUserDto(
                    id=maintenance_rule.id, name=maintenance_rule.created_event.trigger_name
                )
                for maintenance_rule in maintenance_rules
                if maintenance_rule.created_event
            ]
        case MaintenanceRuleStatus.cancelled:
            return [
                MaintenanceRuleUserDto(
                    id=maintenance_rule.cancelled_event.trigger_by_id,
                    name=maintenance_rule.cancelled_event.trigger_name,
                )
                for maintenance_rule in maintenance_rules
                if maintenance_rule.cancelled_event
                and maintenance_rule.cancelled_event.trigger_by_id
                and maintenance_rule.cancelled_event.trigger_name
            ]
