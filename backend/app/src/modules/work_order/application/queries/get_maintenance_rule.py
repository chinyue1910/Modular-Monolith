from dataclasses import dataclass, field
from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import MaintenanceRuleAssembler
from ..dtos import MaintenanceRuleDto


@dataclass(kw_only=True)
class GetMaintenanceRuleQuery(Query[MaintenanceRuleDto]):
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})


@work_order_module.add_query_handler(GetMaintenanceRuleQuery)
async def get_maintenance_rule(
    query: GetMaintenanceRuleQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    maintenance_rule_assembler: MaintenanceRuleAssembler,
) -> MaintenanceRuleDto:
    current_user = await oauth2_provider.get_current_user()
    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=query.maintenance_rule_id, current_user_id=current_user.id
    )
    return await maintenance_rule_assembler.to_dto(maintenance_rule)
