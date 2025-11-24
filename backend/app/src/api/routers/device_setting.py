from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.iot_infra.application.commands import (
    CreateDeviceCommand,
    DeleteDeviceCommand,
    UpdateDeviceCommand,
)
from src.modules.iot_infra.application.queries import GetDeviceQuery, GetPlantDevicesQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.device_setting import CreateDevice, DeviceInfo, DeviceResponse, UpdateDevice
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/devices",
    summary="取得案場下所有Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[DeviceInfo],
)
async def get_plant_devices(
    pagination: PaginationQueryDep, application: ApplicationDep, plant_id: GenericUUID
):
    query = GetPlantDevicesQuery(plant_id=plant_id)
    total, devices = await application.execute_query(query, pagination)
    return PaginationResponse[DeviceInfo](
        **asdict(pagination),
        total=total,
        items=[DeviceInfo(**asdict(device)) for device in devices],
    )


@router.get(
    "/devices/{device_id}",
    summary="取得單一Device資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=DeviceResponse,
)
async def get_device(application: ApplicationDep, device_id: GenericUUID):
    query = GetDeviceQuery(device_id=device_id)
    device = await application.execute_query(query)
    return DeviceResponse(**asdict(device))


@router.post(
    "plants/{plant_id}/devices",
    summary="建立Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_device"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_device(plant_id: GenericUUID, application: ApplicationDep, data: CreateDevice):
    command = CreateDeviceCommand(plant_id=plant_id, **data.model_dump())
    await application.execute_command(command)


@router.patch(
    "/devices/{device_id}",
    summary="更新Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_device"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_device(device_id: GenericUUID, application: ApplicationDep, data: UpdateDevice):
    command = UpdateDeviceCommand(device_id=device_id, **data.model_dump())
    await application.execute_command(command)


@router.delete(
    "/devices/{device_id}",
    summary="刪除Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_device"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_device(device_id: GenericUUID, application: ApplicationDep):
    command = DeleteDeviceCommand(device_id=device_id)
    await application.execute_command(command)
