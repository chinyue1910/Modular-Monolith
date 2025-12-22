from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class RejectMaintenanceRuleCommand(Command):
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    message: str = field(metadata={"description": "拒絕原因"})


@work_order_module.add_command_handler(RejectMaintenanceRuleCommand)
async def reject_maintenance_rule(
    command: RejectMaintenanceRuleCommand,
    oauth2_provider: OAuth2Provider,
    maintenance_rule_repository: MaintenanceRuleRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=command.maintenance_rule_id, current_user_id=current_user.id
    )
    maintenance_rule.reject(message=command.message)
    await maintenance_rule_repository.persist(maintenance_rule)
