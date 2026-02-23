from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AlertRuleRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class DeleteAlertRuleCommand(Command):
    alert_rule_id: GenericUUID = field(metadata={"description": "警報規則 ID"})


@alarm_module.register_handler(DeleteAlertRuleCommand)
async def delete_alert_rule(
    command: DeleteAlertRuleCommand,
    alert_rule_repository: AlertRuleRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    alert_rule = await access_policy_service.can_access_alert_rule(
        alert_rule_id=command.alert_rule_id, current_user_id=current_user.id
    )
    await alert_rule_repository.remove(alert_rule)
