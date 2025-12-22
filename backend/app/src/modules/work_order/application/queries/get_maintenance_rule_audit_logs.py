from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import AuditLogDto


@dataclass(kw_only=True)
class GetMaintenanceRuleAuditLogsQuery(Query[list[AuditLogDto]]):
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})


@work_order_module.add_query_handler(GetMaintenanceRuleAuditLogsQuery)
async def get_maintenance_rule_audit_logs(
    query: GetMaintenanceRuleAuditLogsQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[AuditLogDto]:
    current_user = await oauth2_provider.get_current_user()
    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=query.maintenance_rule_id, current_user_id=current_user.id
    )
    return [
        AuditLogDto(
            id=audit_log.id,
            action=audit_log.event_type,
            occurred_on=audit_log.occurred_on,
            occurred_by=audit_log.name,
            reason=audit_log.message,
        )
        for audit_log in maintenance_rule.audit_logs
    ]
