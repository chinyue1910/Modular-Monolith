from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from src.modules.iot_infra.application.queries import GetPlantNodesQuery
from src.modules.ems.application.queries import GetKwhUsageTrendQuery, GetDemandKwTrendQuery
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.ems_overview import (
    DeviceInfo,
    DeviceKwhUsageTrend,
    KwhUsage,
    DeviceDemandKwTrend,
    DemandKw,
)

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/plants/{plant_id}/devices",
    summary="取得案場設備列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceInfo],
)
async def get_plant_devices(application: ApplicationDep, plant_id: GenericUUID):
    query = GetPlantNodesQuery(plant_id=plant_id, device_type=DeviceTypeEnum.power_meter)
    devices = await application.execute(query)
    return [DeviceInfo(**asdict(device)) for device in devices]


@router.get(
    "/get_devices_kwh_usage",
    summary="取得設備用電量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceKwhUsageTrend],
)
async def get_devices_kwh_usage(
    application: ApplicationDep,
    start: date,
    end: date,
    device_ids: Annotated[list[GenericUUID], Query(min_length=1)],
    range_type: Literal["hours", "days"],
):
    query = GetKwhUsageTrendQuery(start=start, end=end, area_ids=device_ids, group_type=range_type)
    devices_kwh = await application.execute(query)
    return [
        DeviceKwhUsageTrend(
            id=device_kwh.id,
            name=device_kwh.name,
            kwh_list=[KwhUsage(**asdict(kwh_usage)) for kwh_usage in device_kwh.kwh_list],
        )
        for device_kwh in devices_kwh
    ]


@router.get(
    "/get_devices_demand_kw",
    summary="取得設備用電需量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceKwhUsageTrend],
)
async def get_devices_demand_kw(
    application: ApplicationDep,
    start: date,
    end: date,
    device_ids: Annotated[list[GenericUUID], Query(min_length=1)],
    range_type: Literal["hours", "days"],
):
    query = GetDemandKwTrendQuery(
        start=datetime.combine(start, datetime.min.time()),
        end=datetime.combine(end, datetime.max.time()),
        area_ids=device_ids,
        group_type=range_type,
    )
    devices_demand_kw = await application.execute(query)
    return [
        DeviceDemandKwTrend(
            id=device_demand_kw.id,
            name=device_demand_kw.name,
            demand_kw_list=[
                DemandKw(**asdict(demand_kw)) for demand_kw in device_demand_kw.demand_kw_list
            ],
        )
        for device_demand_kw in devices_demand_kw
    ]
