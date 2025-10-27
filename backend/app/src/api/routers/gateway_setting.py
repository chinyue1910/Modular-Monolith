from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Body, Depends, status

from src.modules.iot_infra.application.commands import (
    
)
from src.modules.iot_infra.application.queries import GetGatewaysQuery
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.iot_infra.application.queries import GetPlantQuery, GetPlantsQuery

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.paginate import PaginationResponse
from ..schemas.gateway_setting import GatewayInfo

module_item = Path(__file__).parents[2].name

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/gateways",
    summary="取得案場下所有Gateway",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[GatewayInfo],
)
async def get_gateways(
    pagination: PaginationQueryDep,
    application: ApplicationDep,
    plant_id: GenericUUID,
):
    query = GetGatewaysQuery(plant_id=plant_id)
    total, gateways = await application.execute_query(query, pagination)
    return PaginationResponse[GatewayInfo](
        **asdict(pagination), total=total, items=[GatewayInfo(**asdict(gateway)) for gateway in gateways]
    )


@router.get(
    "/gateways/{gateway_id}",
    summary="取得特定Gateway資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=GatewayResponse,
)
async def get_single_gateway(
    gateway_id: int,
    gateway_setting_service: GatewaySettingServiceDep,
    current_user_id: CurrentUserDep,
):
    gateway = await gateway_setting_service.access_check(
        gateway_id=gateway_id, current_user=current_user
    )
    return gateway


@router.post(
    "/plants/{plant_id}/gateways",
    summary="建立Gateway",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    response_model=GatewayResponse,
)
async def create_gateway(
    plant_id: int,
    data: CreateGateway,
    plant_setting_service: PlantSettingServiceDep,
    gateway_setting_service: GatewaySettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    gateway = await gateway_setting_service.create_gateway(plant_id=plant_id, data=data)
    return gateway


@router.patch(
    "/gateways/{gateway_id}",
    summary="更新Gateway",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    response_model=GatewayResponse,
)
async def update_gateway(
    gateway_id: int,
    data: UpdateGateway,
    gateway_setting_service: GatewaySettingServiceDep,
    current_user_id: CurrentUserDep,
):
    updated_gateway = await gateway_setting_service.update_gateway(
        gateway_id=gateway_id, data=data, current_user=current_user
    )
    return updated_gateway


@router.delete(
    "/gateways/{gateway_id}",
    summary="刪除Gateway",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_gateway(
    gateway_id: int,
    gateway_setting_service: GatewaySettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await gateway_setting_service.delete_gateway(gateway_id=gateway_id, current_user=current_user)


@router.get(
    "/device_types",
    summary="取得所有設備類型",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=list[DeviceType],
)
async def get_all_device_types():
    return device_types


@router.get(
    "/plants/{plant_id}/devices",
    summary="取得案場下所有設備",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=PaginationResponse[DeviceInfo],
)
async def get_devices_by_plant(
    plant_id: int,
    pagination: PaginationQueryDep[DeviceInfo],
    plant_setting_service: PlantSettingServiceDep,
    device_setting_service: DeviceSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    devices = await device_setting_service.get_devices_by_plant(plant_id=plant_id)

    return pagination.apply(items=[DeviceInfo.from_orm(device) for device in devices])


@router.get(
    "/stations/{station_id}/devices",
    summary="取得站點下所有設備",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=PaginationResponse[DeviceInfo],
)
async def get_devices_by_station(
    station_id: int,
    pagination: PaginationQueryDep[DeviceInfo],
    station_setting_service: StationSettingServiceDep,
    device_setting_service: DeviceSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await station_setting_service.access_check(station_id=station_id, current_user=current_user)
    devices = await device_setting_service.get_devices_by_station(station_id=station_id)

    return pagination.apply(items=[DeviceInfo.from_orm(device) for device in devices])


@router.get(
    "/devices/{device_id}",
    summary="取得特定設備資訊",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=DeviceResponse,
)
async def get_single_device(
    device_id: int,
    device_setting_service: DeviceSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    device = await device_setting_service.access_check(
        device_id=device_id, current_user=current_user
    )
    return device


@router.post(
    "/stations/{station_id}//devices",
    summary="建立設備",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    response_model=DeviceResponse,
)
async def create_device(
    station_id: int,
    data: CreateDevice,
    station_setting_service: StationSettingServiceDep,
    device_setting_service: DeviceSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await station_setting_service.access_check(station_id=station_id, current_user=current_user)
    device = await device_setting_service.create_device(station_id=station_id, data=data)
    return device


@router.patch(
    "/devices/{device_id}",
    summary="更新設備",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    response_model=DeviceResponse,
)
async def update_device(
    device_id: int,
    data: UpdateDevice,
    device_setting_service: DeviceSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    updated_device = await device_setting_service.update_device(
        device_id=device_id, data=data, current_user=current_user
    )
    return updated_device


@router.delete(
    "/devices/{device_id}",
    summary="刪除設備",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_device(
    device_id: int,
    device_setting_service: DeviceSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await device_setting_service.delete_device(device_id=device_id, current_user=current_user)


@router.get(
    "/plants/{plant_id}/tags",
    summary="取得案場下所有感測器",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=PaginationResponse[DeviceBindingTagInfo | UnbindingTagInfo],
)
async def get_tags_by_plant(
    plant_id: int,
    binding: bool,
    pagination: PaginationQueryDep[DeviceBindingTagInfo | UnbindingTagInfo],
    plant_setting_service: PlantSettingServiceDep,
    tag_setting_service: TagSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await plant_setting_service.access_check(plant_id=plant_id, current_user=current_user)
    if binding:
        return pagination.apply(
            items=[
                DeviceBindingTagInfo.from_orm(device)
                for device in await tag_setting_service.get_devices_binding_tags_by_plant(
                    plant_id=plant_id
                )
            ]
        )
    else:
        return pagination.apply(
            items=[
                UnbindingTagInfo.from_orm(tag)
                for tag in await tag_setting_service.get_unbinding_tags_by_plant(plant_id=plant_id)
            ]
        )


@router.get(
    "/devices/{device_id}/tags",
    summary="取得設備下所有感測器",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=list[TagInfo],
)
async def get_tags_by_device(
    device_id: int,
    device_setting_service: DeviceSettingServiceDep,
    tag_setting_service: TagSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await device_setting_service.access_check(device_id=device_id, current_user=current_user)
    tags = await tag_setting_service.get_device_binding_tags(device_id=device_id)
    return tags


@router.get(
    "/tags/{tag_id}",
    summary="取得特定感測器資訊",
    dependencies=[Depends(authenticate(permissions=["view_page"]))],
    response_model=TagResponse,
)
async def get_single_tag(
    tag_id: int,
    tag_setting_service: TagSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    tag = await tag_setting_service.get_single_tag(tag_id=tag_id, current_user=current_user)
    return TagResponse.from_orm(tag)


@router.patch(
    "/tags/{tag_id}",
    summary="更新感測器綁定",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    response_model=TagResponse,
)
async def update_tag(
    tag_id: int,
    data: UpdateTag,
    device_setting_service: DeviceSettingServiceDep,
    tag_setting_service: TagSettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await device_setting_service.access_check(device_id=data.device_id, current_user=current_user)
    updated_tag = await tag_setting_service.update_tag(
        tag_id=tag_id, data=data, current_user=current_user
    )
    return TagResponse.from_orm(updated_tag)


@router.patch(
    "/devices/{device_id}/tags",
    summary="更新設備下感測器綁定",
    dependencies=[Depends(authenticate(permissions=["update_system_setting"]))],
    response_model=list[TagInfo],
)
async def update_device_tags(
    device_id: int,
    data: Annotated[list[BindingTag], Body(min_length=1)],
    device_setting_service: DeviceSettingServiceDep,
    tag_setting_service: TagSettingServiceDep,
    gateway_setting_service: GatewaySettingServiceDep,
    current_user_id: CurrentUserDep,
):
    await device_setting_service.access_check(device_id=device_id, current_user=current_user)
    for tag_data in data:
        await gateway_setting_service.access_check(
            gateway_id=tag_data.gateway_id, current_user=current_user
        )
    updated_tags = await tag_setting_service.update_device_tags(
        device_id=device_id, data=data, current_user=current_user
    )
    return updated_tags
