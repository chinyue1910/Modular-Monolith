from dataclasses import dataclass, field
from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import MaintainRuleAssembler
from ..dtos import MaintainRuleDto


@dataclass(kw_only=True)
class GetMaintainRuleQuery(Query[MaintainRuleDto]):
    maintain_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})


@work_order_module.add_query_handler(GetMaintainRuleQuery)
async def get_maintain_rule(
    query: GetMaintainRuleQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    maintain_rule_assembler: MaintainRuleAssembler,
) -> MaintainRuleDto:
    current_user = await oauth2_provider.get_current_user()
    maintain_rule = await access_policy_service.can_access_maintain_rule(
        maintain_rule_id=query.maintain_rule_id, current_user_id=current_user.id
    )
    return await maintain_rule_assembler.to_dto(maintain_rule)
