from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.modules.iot_infra.application.queries import GetPlantNodesQuery, GetPlantDevicesQuery
from src.modules.ems.application.queries import GetKwhUsageComparisionQuery
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.electricity_consumption_ratio import AreaInfo, AreaKwhUsage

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
    "/get_areas_kwh_usage",
    summary="取得各區域用電量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[AreaKwhUsage],
)
async def get_areas_kwh_usage(
    application: ApplicationDep,
    start_date: date,
    end_date: date,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetKwhUsageComparisionQuery(start_date=start_date, end_date=end_date, area_ids=area_ids)
    areas_kwh = await application.execute(query)
    return [AreaKwhUsage(**asdict(area_kwh)) for area_kwh in areas_kwh]
