from dataclasses import dataclass, field
from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import WorkOrderAssembler
from ..dtos import WorkOrderDto
from ..services import InstantCacheService


@dataclass(kw_only=True)
class GetWorkOrderQuery(Query[WorkOrderDto]):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})


@work_order_module.add_query_handler(GetWorkOrderQuery)
async def get_work_order(
    query: GetWorkOrderQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    work_order_assembler: WorkOrderAssembler,
    instant_cache_service: InstantCacheService,
) -> WorkOrderDto:
    current_user = await oauth2_provider.get_current_user()
    if await instant_cache_service.is_cached(query.work_order_id, current_user.id):
        return await instant_cache_service.can_access_work_order_cached(
            query.work_order_id, current_user.id
        )
    else:
        work_order = await access_policy_service.can_access_work_order(
            work_order_id=query.work_order_id, current_user_id=current_user.id
        )
        return await work_order_assembler.to_dto(work_order)
