from dataclasses import dataclass, field

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CancelMaintenanceRuleCommand(Command):
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    message: str = field(metadata={"description": "終止原因"})


@work_order_module.add_command_handler(CancelMaintenanceRuleCommand)
async def cancel_maintenance_rule(
    command: CancelMaintenanceRuleCommand,
    maintenance_rule_repository: MaintenanceRuleRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    assert command.trigger_by_id is not None
    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=command.maintenance_rule_id, current_user_id=command.trigger_by_id
    )
    maintenance_rule.cancel(correlation_id=command.id, message=command.message)
    await maintenance_rule_repository.persist(maintenance_rule)
