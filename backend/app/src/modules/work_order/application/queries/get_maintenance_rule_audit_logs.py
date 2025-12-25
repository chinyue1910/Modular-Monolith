from dataclasses import dataclass, field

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
    access_policy_service: AccessPolicyService,
) -> list[AuditLogDto]:
    assert query.trigger_by_id is not None
    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=query.maintenance_rule_id, current_user_id=query.trigger_by_id
    )
    return [
        AuditLogDto(
            id=audit_log.id,
            action=audit_log.event_type,
            occurred_on=audit_log.occurred_on,
            occurred_by=audit_log.trigger_name if audit_log.trigger_name else "System",
            reason=audit_log.message,
        )
        for audit_log in maintenance_rule.audit_logs
    ]
