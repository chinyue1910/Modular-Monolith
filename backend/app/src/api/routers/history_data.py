from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Literal, Annotated

from fastapi import APIRouter, Depends, Query, status

from src.modules.iot_infra.application.commands import ExportRawDataCommand
from src.modules.iot_infra.application.queries import (
    GetSensorTagRawDataQuery,
    GetPlantDevicesQuery,
)
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.history_data import DeviceInfo, RawDataInfo, SensorTagInfo

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/devices",
    summary="取得案場下所有Device",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceInfo],
)
async def get_plant_devices(application: ApplicationDep, plant_id: GenericUUID):
    query = GetPlantDevicesQuery(plant_id=plant_id)
    devices = await application.execute(query)
    return [
        DeviceInfo(
            id=device.id,
            name=device.name,
            sensor_tags=[
                SensorTagInfo(id=sensor_tag.id, name=sensor_tag.name)
                for sensor_tag in device.sensor_tags
            ],
        )
        for device in devices
    ]


@router.get(
    "/sensor_tags/{sensor_tag_id}/raw_data",
    summary="取得感測標籤的原始資料",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[RawDataInfo],
)
async def get_sensor_tag_raw_data(
    application: ApplicationDep,
    sensor_tag_id: GenericUUID,
    start_date: date,
    end_date: date,
    group_type: Literal["minutes", "quarters", "hours", "days"] = "minutes",
    stat_type: Literal["latest", "max", "min", "avg", "oldest"] = "latest",
):
    query = GetSensorTagRawDataQuery(
        sensor_tag_id=sensor_tag_id,
        start_date=start_date,
        end_date=end_date,
        group_type=group_type,
        stat_type=stat_type,
    )
    raw_data = await application.execute(query)
    return [RawDataInfo(**asdict(data)) for data in raw_data]


@router.post(
    "/sensor_tags/raw_data/export",
    summary="匯出感測標籤的原始資料",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["export_raw_data"]))],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def export_sensor_tag_raw_data(
    application: ApplicationDep,
    sensor_tag_ids: Annotated[list[GenericUUID], Query(min_items=1)],
    start_date: date,
    end_date: date,
):
    command = ExportRawDataCommand(
        sensor_tag_ids=sensor_tag_ids, start_date=start_date, end_date=end_date
    )
    await application.execute(command)
