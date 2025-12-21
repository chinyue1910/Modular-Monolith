from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import MaintainRuleRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class ResubmitMaintainRuleCommand(Command):
    maintain_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})


@work_order_module.add_command_handler(ResubmitMaintainRuleCommand)
async def resubmit_maintain_rule(
    command: ResubmitMaintainRuleCommand,
    oauth2_provider: OAuth2Provider,
    maintain_rule_repository: MaintainRuleRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    maintain_rule = await access_policy_service.can_access_maintain_rule(
        maintain_rule_id=command.maintain_rule_id, current_user_id=current_user.id
    )
    maintain_rule.resubmit(current_user_id=current_user.id)
    await maintain_rule_repository.persist(maintain_rule)
