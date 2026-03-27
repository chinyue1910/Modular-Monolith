from dataclasses import asdict
from pathlib import Path
from datetime import date
from fastapi import APIRouter, Depends

from src.modules.iot_infra.application.queries import (
    GetDeviceCategoriesQuery,
    GetPlantDevicesStatusQuery,
    GetPlantNodesQuery,
    GetDeviceUptimeQuery,
)
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.realtime_monitor import DeviceInfo, DeviceTypeInfo, NodeInfo, UptimeInfo

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/nodes",
    summary="取得案場下所有節點",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[NodeInfo],
)
async def get_plant_nodes(application: ApplicationDep, plant_id: GenericUUID):
    query = GetPlantNodesQuery(plant_id=plant_id)
    nodes = await application.execute(query)
    return [NodeInfo(**asdict(node)) for node in nodes]


@router.get(
    "/device_types",
    summary="取得支援的設備類型列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceTypeInfo],
)
async def get_device_types(application: ApplicationDep):
    query = GetDeviceCategoriesQuery()
    device_categories = await application.execute(query)
    return [DeviceTypeInfo(**asdict(device_category)) for device_category in device_categories]


@router.get(
    "/plants/{plant_id}/devices/status",
    summary="取得案場下所有設備狀態",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[DeviceInfo],
)
async def get_plant_devices_status(
    application: ApplicationDep,
    plant_id: GenericUUID,
    pagination: PaginationQueryDep,
    offset_minutes: int,
    node_id: GenericUUID | None = None,
    connected: bool | None = None,
    device_type: DeviceTypeEnum | None = None,
):
    query = GetPlantDevicesStatusQuery(
        plant_id=plant_id,
        offset_minutes=offset_minutes,
        connected=connected,
        device_type=device_type,
        node_id=node_id,
    )
    total, devices = await application.execute(query, pagination)
    return PaginationResponse[DeviceInfo](
        **asdict(pagination),
        total=total,
        items=[
            DeviceInfo(
                id=device.id,
                name=device.name,
                connected=device.connected,
                device_type=device.device_category.zh_name,
                plant_name=device.plant_name,
                updated_at=device.updated_at,
            )
            for device in devices
        ],
    )


@router.get(
    "/devices/{device_id}/uptime",
    summary="取得設備的連線紀錄",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[UptimeInfo],
)
async def get_device_uptime(
    application: ApplicationDep, device_id: GenericUUID, start_date: date, end_date: date
):
    query = GetDeviceUptimeQuery(device_id=device_id, start_date=start_date, end_date=end_date)
    device_status = await application.execute(query)
    return [UptimeInfo(**asdict(device_uptime)) for device_uptime in device_status.uptime]
