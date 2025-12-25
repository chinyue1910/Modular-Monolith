from dataclasses import dataclass, field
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
    access_policy_service: AccessPolicyService,
    work_order_assembler: WorkOrderAssembler,
    instant_cache_service: InstantCacheService,
) -> WorkOrderDto:
    assert query.trigger_by_id is not None
    if await instant_cache_service.is_cached(query.work_order_id, query.trigger_by_id):
        return await instant_cache_service.can_access_work_order_cached(
            query.work_order_id, query.trigger_by_id
        )
    else:
        work_order = await access_policy_service.can_access_work_order(
            work_order_id=query.work_order_id, current_user_id=query.trigger_by_id
        )
        return await work_order_assembler.to_dto(work_order)
