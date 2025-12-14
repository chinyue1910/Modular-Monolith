from dataclasses import dataclass, field
from datetime import date

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService
from ..assemblers import WorkOrderAssembler
from ..dtos import WorkOrderDto


@dataclass(kw_only=True)
class GetPlantWorkOrdersQuery(Query[list[WorkOrderDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    start_date: date | None = field(default=None, metadata={"description": "開始日期"})
    end_date: date | None = field(default=None, metadata={"description": "結束日期"})


@work_order_module.add_query_handler(GetPlantWorkOrdersQuery)
async def get_plant_work_orders(
    query: GetPlantWorkOrdersQuery,
    pagination: PaginationQuery | None,
    oauth2_provider: OAuth2Provider,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
    work_order_assembler: WorkOrderAssembler,
) -> list[WorkOrderDto] | tuple[int, list[WorkOrderDto]]:
    current_user = await oauth2_provider.get_current_user()
    if query.plant_id:
        _ = await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )

    if pagination is None:
        work_orders = (
            await work_order_repository.get_by_plant_id(
                plant_id=query.plant_id,
                start_date=query.start_date,
                end_date=query.end_date,
            )
            if query.plant_id
            else await work_order_repository.get_by_user_id(
                user_id=current_user.id,
                start_date=query.start_date,
                end_date=query.end_date,
            )
        )
        return [await work_order_assembler.to_dto(work_order) for work_order in work_orders]

    total, work_orders = (
        await work_order_repository.get_by_plant_id(
            plant_id=query.plant_id,
            start_date=query.start_date,
            end_date=query.end_date,
            page=pagination.page,
            size=pagination.size,
        )
        if query.plant_id
        else await work_order_repository.get_by_user_id(
            user_id=current_user.id,
            start_date=query.start_date,
            end_date=query.end_date,
            page=pagination.page,
            size=pagination.size,
        )
    )
    return total, [await work_order_assembler.to_dto(work_order) for work_order in work_orders]
