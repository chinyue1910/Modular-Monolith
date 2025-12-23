from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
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
    oauth2_provider: OAuth2Provider,
    maintenance_rule_repository: MaintenanceRuleRepository,
) -> list[MaintenanceRuleUserDto]:
    current_user = await oauth2_provider.get_current_user()
    maintenance_rules = await maintenance_rule_repository.get_by_user_id(
        user_id=current_user.id, status=query.maintenance_rule_status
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
