from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import AuditLogDto


@dataclass(kw_only=True)
class GetMaintainRuleAuditLogsQuery(Query[list[AuditLogDto]]):
    maintain_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})


@work_order_module.add_query_handler(GetMaintainRuleAuditLogsQuery)
async def get_maintain_rule_audit_logs(
    query: GetMaintainRuleAuditLogsQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[AuditLogDto]:
    current_user = await oauth2_provider.get_current_user()
    maintain_rule = await access_policy_service.can_access_maintain_rule(
        maintain_rule_id=query.maintain_rule_id, current_user_id=current_user.id
    )
    return [
        AuditLogDto(
            id=audit_log.id,
            action=audit_log.event_type,
            occurred_on=audit_log.occurred_on,
            occurred_by=audit_log.name,
            reason=audit_log.message,
        )
        for audit_log in maintain_rule.audit_logs
    ]
