from pathlib import Path
from dataclasses import asdict

from fastapi import APIRouter, Depends, status

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.work_order_list import WorkOrderInfo
from src.modules.work_order.application.queries import GetPlantWorkOrdersQuery
from src.seedwork.domain.value_objects import GenericUUID
from datetime import date


module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/work_orders",
    summary="取得工單列表",
    response_model=PaginationResponse[WorkOrderInfo],
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
)
async def get_work_orders(
    application: ApplicationDep,
    pagination: PaginationQueryDep,
    plant_id: GenericUUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    query = GetPlantWorkOrdersQuery(plant_id=plant_id, start_date=start_date, end_date=end_date)
    total, work_orders = await application.execute_query(query, pagination)
    return PaginationResponse[WorkOrderInfo](
        **asdict(pagination),
        total=total,
        items=[WorkOrderInfo(**asdict(work_order)) for work_order in work_orders],
    )


@router.get(
    "/work_orders/{work_order_id}",
    summary="取得單一工單資訊",
    response_model=WorkOrderInfo,
)