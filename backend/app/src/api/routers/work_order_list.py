import re
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status, Body
from fastapi.responses import StreamingResponse

from src.modules.work_order.application.commands import (
    AssignWorkOrderCommand,
    CancelWorkOrderCommand,
    CompleteWorkOrderCommand,
    StartWorkOrderCommand,
    UploadWorkOrderImageCommand,
    CreateMaintainRuleCommand,
)
from src.modules.iot_infra.application.queries import GetPlantDevicesQuery
from src.modules.shared.domain.value_objects import FileObject
from src.modules.work_order.application.queries import (
    GetPlantWorkOrdersQuery,
    GetWorkOrderImageQuery,
    GetWorkOrderQuery,
)
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.work_order_list import AssignWorker, WorkOrderInfo, WorkOrderResponse, DeviceInfo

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


@router.patch(
    "/work_orders/{work_order_id}/assign_worker",
    summary="指派工單",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_work_order"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def assign_worker(
    work_order_id: GenericUUID, data: AssignWorker, application: ApplicationDep
):
    command = AssignWorkOrderCommand(work_order_id=work_order_id, **data.model_dump())
    await application.execute_command(command)


@router.post(
    "/work_orders/{work_order_id}/start",
    summary="開始工單",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_work_order"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def start_work_order(
    work_order_id: GenericUUID,
    remark: Annotated[str | None, Body(default=None)],
    application: ApplicationDep,
):
    command = StartWorkOrderCommand(work_order_id=work_order_id, remark=remark)
    await application.execute_command(command)


@router.post(
    "/work_orders/{work_order_id}/upload_image",
    summary="上傳工單圖片",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_work_order"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def upload_work_order_image(
    work_order_id: GenericUUID, file: UploadFile, application: ApplicationDep
):
    if file.size and file.size > 2 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="圖片大小不能超過 2MB")

    if not file.content_type or not bool(re.match(r"^image\/\w+$", file.content_type)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="無效的圖片格式")

    command = UploadWorkOrderImageCommand(
        work_order_id=work_order_id,
        file=FileObject(
            filename=file.filename or "",
            content_type=file.content_type,
            stream=file.file,
            size=file.size or 0,
        ),
    )
    await application.execute_command(command)


@router.post(
    "/work_orders/{work_order_id}/complete",
    summary="完成工單",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["update_work_order"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def complete_work_order(
    work_order_id: GenericUUID,
    remark: Annotated[str | None, Body(default=None)],
    application: ApplicationDep,
):
    command = CompleteWorkOrderCommand(work_order_id=work_order_id, remark=remark)
    await application.execute_command(command)


@router.delete(
    "/work_orders/{work_order_id}/cancel",
    summary="取消工單",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["delete_work_order"]))
    ],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def cancel_work_order(
    work_order_id: GenericUUID,
    remark: Annotated[str | None, Body(default=None)],
    application: ApplicationDep,
):
    command = CancelWorkOrderCommand(work_order_id=work_order_id, remark=remark)
    await application.execute_command(command)


@router.get(
    "/devices",
    summary="取得設備列表",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_maintain_rule"]))
    ],
    response_model=list[DeviceInfo],
)
async def get_devices(application: ApplicationDep, plant_id: GenericUUID | None = None):
    query = GetPlantDevicesQuery(plant_id=plant_id)
    devices = await application.execute_query(query)
    return [DeviceInfo(**asdict(device)) for device in devices]
