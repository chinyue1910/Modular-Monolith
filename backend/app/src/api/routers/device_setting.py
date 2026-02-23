from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, status

from src.modules.iot_infra.application.commands import (
    CreateDeviceCommand,
    DeleteDeviceCommand,
    UpdateDeviceCommand,
)
from src.modules.iot_infra.application.queries import (
    GetDeviceQuery,
    GetPlantDevicesQuery,
    GetDeviceCategoriesQuery,
)
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.device_setting import (
    CreateDevice,
    DeviceInfo,
    DeviceResponse,
    UpdateDevice,
    SensorTagInfo,
    DeviceTypeMetadata,
    DeviceAttributeMetaData,
)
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
    total, devices = await application.execute(query, pagination)
    return PaginationResponse[DeviceInfo](
        **asdict(pagination),
        total=total,
        items=[
            DeviceInfo(
                id=device.id,
                name=device.name,
                device_type=device.device_category.zh_name,
                plant_id=device.plant_id,
                plant_name=device.plant_name,
                creator=device.creator,
            )
            for device in devices
        ],
    )


@router.get(
    "/devices/{device_id}",
    summary="取得單一Device資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=DeviceResponse,
)
async def get_single_device(application: ApplicationDep, device_id: GenericUUID):
    query = GetDeviceQuery(device_id=device_id)
    device = await application.execute(query)
    return DeviceResponse(
        id=device.id,
        name=device.name,
        device_type=device.device_category.zh_name,
        plant_id=device.plant_id,
        plant_name=device.plant_name,
        creator=device.creator,
        sensor_tags=[
            SensorTagInfo(
                id=sensor_tag.id,
                name=sensor_tag.name,
                data_type=sensor_tag.data_type,
                topic=sensor_tag.topic,
            )
            for sensor_tag in device.sensor_tags
            if sensor_tag.data_type
        ],
    )


@router.get(
    "/device_types",
    summary="取得支援的Device類型列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceTypeMetadata],
)
async def get_device_types(application: ApplicationDep):
    query = GetDeviceCategoriesQuery()
    device_categories = await application.execute(query)
    return [
        DeviceTypeMetadata(
            en_name=device_category.en_name,
            zh_name=device_category.zh_name,
            required_attributes=[
                DeviceAttributeMetaData(
                    en_name=attribute.en_name,
                    zh_name=attribute.zh_name,
                    unit=attribute.unit,
                )
                for attribute in device_category.required_attributes.values()
            ],
        )
        for device_category in device_categories
    ]


@router.post(
    "/plants/{plant_id}/devices",
    summary="建立Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["create_device"]))],
    status_code=status.HTTP_201_CREATED,
)
async def create_device(plant_id: GenericUUID, application: ApplicationDep, data: CreateDevice):
    command = CreateDeviceCommand(
        plant_id=plant_id,
        **data.model_dump(exclude={"sensor_tag_metadata"}),
        sensor_tag_metadata={
            item.sensor_tag_id: item.attribute_name for item in data.sensor_tag_metadata
        },
    )
    await application.execute(command)


@router.patch(
    "/devices/{device_id}",
    summary="更新Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["update_device"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_device(device_id: GenericUUID, application: ApplicationDep, data: UpdateDevice):
    command = UpdateDeviceCommand(
        device_id=device_id,
        **data.model_dump(exclude={"sensor_tag_metadata"}),
        sensor_tag_metadata={
            item.sensor_tag_id: item.attribute_name for item in data.sensor_tag_metadata
        },
    )
    await application.execute(command)


@router.delete(
    "/devices/{device_id}",
    summary="刪除Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["delete_device"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_device(device_id: GenericUUID, application: ApplicationDep):
    command = DeleteDeviceCommand(device_id=device_id)
    await application.execute(command)
