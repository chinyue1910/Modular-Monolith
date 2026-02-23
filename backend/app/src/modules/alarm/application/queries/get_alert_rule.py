from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import AlertRuleAssembler
from ..dtos import AlertRuleDto


@dataclass(kw_only=True)
class GetAlertRuleQuery(Query[AlertRuleDto]):
    alert_rule_id: GenericUUID = field(metadata={"description": "警報規則 ID"})


@alarm_module.register_handler(GetAlertRuleQuery)
async def get_alert_rule(
    query: GetAlertRuleQuery,
    access_policy_service: AccessPolicyService,
    alert_rule_assembler: AlertRuleAssembler,
    current_user: CurrentUser,
) -> AlertRuleDto:
    alert_rule = await access_policy_service.can_access_alert_rule(
        alert_rule_id=query.alert_rule_id, current_user_id=current_user.id
    )
    return await alert_rule_assembler.to_dto(alert_rule)
