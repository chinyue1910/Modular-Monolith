import re
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status, Body
from fastapi.responses import StreamingResponse

from src.modules.work_order.application.commands import (
    AssignWorkOrderCommand,
    CompleteWorkOrderCommand,
    StartWorkOrderCommand,
    UploadWorkOrderImageCommand,
    DeleteWorkOrderCommand,
)
from src.modules.shared.domain.value_objects import FileObject
from src.modules.work_order.application.queries import (
    GetPlantWorkOrdersQuery,
    GetWorkOrderImageQuery,
    GetWorkOrderQuery,
)
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.work_order.domain.value_objects import WorkOrderType

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.maintenance_history import (
    AssignWorker,
    WorkOrderInfo,
    WorkOrderResponse,
)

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
    date_filter_type: Literal["dispatched_at", "expect_completed_at", None] = "dispatched_at",
    start_date: date | None = None,
    end_date: date | None = None,
    search: str | None = None,
):
    query = GetPlantWorkOrdersQuery(
        plant_id=plant_id,
        work_order_type=WorkOrderType.incident,
        date_filter_type=date_filter_type,
        start_date=start_date,
        end_date=end_date,
        search=search,
        is_completed=True,
    )
    total, work_orders = await application.execute_query(query, pagination)
    return PaginationResponse[WorkOrderInfo](
        **asdict(pagination),
        total=total,
        items=[WorkOrderInfo(**asdict(work_order)) for work_order in work_orders],
    )


@router.get(
    "/work_orders/{work_order_id}",
    summary="取得單一工單資訊",
    response_model=WorkOrderResponse,
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
)
async def get_work_order(application: ApplicationDep, work_order_id: GenericUUID):
    query = GetWorkOrderQuery(work_order_id=work_order_id)
    work_order = await application.execute_query(query)
    return WorkOrderResponse(**asdict(work_order))


@router.get(
    "/work_orders/{work_order_id}/images/{image_id}",
    summary="取得工單圖片",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_class=StreamingResponse,
)
async def get_work_order_image(
    work_order_id: GenericUUID, image_id: GenericUUID, application: ApplicationDep
):
    query = GetWorkOrderImageQuery(work_order_id=work_order_id, image_id=image_id)
    image_stream = await application.execute_query(query)
    return StreamingResponse(
        content=image_stream.stream,
        media_type=image_stream.content_type,
        headers={"Content-Disposition": f'attachment; filename="{image_stream.filename}"'},
    )
