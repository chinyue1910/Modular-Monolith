from dataclasses import dataclass, field
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import WorkOrderAssembler, InstantCacheAssembler
from ..dtos import WorkOrderDto


@dataclass(kw_only=True)
class GetWorkOrderQuery(Query[WorkOrderDto]):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})


@work_order_module.add_query_handler(GetWorkOrderQuery)
async def get_work_order(
    query: GetWorkOrderQuery,
    access_policy_service: AccessPolicyService,
    work_order_assembler: WorkOrderAssembler,
    instant_cache_assembler: InstantCacheAssembler,
) -> WorkOrderDto:
    assert query.trigger_by_id is not None
    try:
        instant_cache = await access_policy_service.can_access_instant_cache(
            query.work_order_id, query.trigger_by_id
        )
        return await instant_cache_assembler.to_dto(instant_cache)
    except Exception:
        work_order = await access_policy_service.can_access_work_order(
            work_order_id=query.work_order_id, current_user_id=query.trigger_by_id
        )
        return await work_order_assembler.to_dto(work_order)
