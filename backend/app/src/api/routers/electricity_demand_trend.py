from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.modules.ems.application.queries import (
    GetDemandKwTrendQuery,
    GetPlantContractedDemandsQuery,
)
from src.modules.iot_infra.application.queries import GetPlantNodesQuery, GetPlantDevicesQuery
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.electricity_demand_trend import (
    AreaDemandKwInfo,
    AreaInfo,
    DemandKwInfo,
)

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
    "/get_areas_demand_kw",
    summary="取得區域內用電需量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[AreaDemandKwInfo],
)
async def get_areas_demand_kw(
    application: ApplicationDep,
    start_at: datetime,
    end_at: datetime,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetDemandKwTrendQuery(start_at=start_at, end_at=end_at, area_ids=area_ids)
    areas_demand_kw = await application.execute(query)
    return [
        AreaDemandKwInfo(
            id=area_demand_kw.id,
            name=area_demand_kw.name,
            demand_kw=[
                DemandKwInfo(timestamp=demand_kw.timestamp, demand_kw=demand_kw.demand_kw)
                for demand_kw in area_demand_kw.demand_kw_list
            ],
        )
        for area_demand_kw in areas_demand_kw
    ]


@router.get(
    "/plants/{plant_id}/contracted_demands",
    summary="取得案場契約需量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DemandKwInfo],
)
async def get_plant_contracted_demands(
    application: ApplicationDep, start_at: datetime, end_at: datetime, plant_id: GenericUUID
):
    query = GetPlantContractedDemandsQuery(plant_id=plant_id, start_at=start_at, end_at=end_at)
    contracted_demands = await application.execute(query)
    return [
        DemandKwInfo(timestamp=contracted_demand.timestamp, demand_kw=contracted_demand.demand_kw)
        for contracted_demand in contracted_demands
    ]
