from collections import defaultdict
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from src.modules.ems.application.queries import GetKwhUsageTrendQuery
from src.modules.iot_infra.application.queries import GetPlantNodesQuery, GetPlantDevicesQuery
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.electricity_consumption_statistics import AreaInfo, KwhUsage

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/areas",
    summary="取得案場區域列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[AreaInfo],
)
async def get_plant_areas(application: ApplicationDep, plant_id: GenericUUID):
    query = GetPlantNodesQuery(plant_id=plant_id, device_type=DeviceTypeEnum.power_meter)
    nodes = await application.execute(query)
    query = GetPlantDevicesQuery(plant_id=plant_id, device_type=DeviceTypeEnum.power_meter)
    devices = await application.execute(query)
    return [AreaInfo(**asdict(area)) for area in nodes + devices]


@router.get(
    "/get_kwh_usage",
    summary="取得指定時間內用電量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[KwhUsage],
)
async def get_kwh_usage(
    application: ApplicationDep,
    start_date: date,
    end_date: date,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
    range_type: Literal["days", "months"],
):
    query = GetKwhUsageTrendQuery(
        start_date=start_date, end_date=end_date, area_ids=area_ids, group_type=range_type
    )
    area_kwhs = await application.execute(query)
    mapping: defaultdict[datetime, float] = defaultdict(float)
    for area_kwh in area_kwhs:
        for kwh_usage in area_kwh.kwh_list:
            mapping[kwh_usage.timestamp] += kwh_usage.kwh
    return [KwhUsage(timestamp=timestamp, kwh=kwh) for timestamp, kwh in sorted(mapping.items())]
