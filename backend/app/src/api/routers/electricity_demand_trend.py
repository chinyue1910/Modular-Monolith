from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from src.modules.ems.application.queries import GetDemandKwComparisonQuery
from src.modules.iot_infra.application.queries import GetPlantNodesQuery
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.electricity_demand_trend import (
    AreaDemandKwInfo,
    AreaDemandKwResponse,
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
    areas = await application.execute(query)
    return [AreaInfo(**asdict(area)) for area in areas]


@router.get(
    "/get_areas_demand_kw",
    summary="取得區域內用電需量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=AreaDemandKwResponse,
)
async def get_areas_demand_kw(
    application: ApplicationDep,
    start: datetime,
    end: datetime,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetDemandKwComparisonQuery(start=start, end=end, area_ids=area_ids)
    areas_demand_kw = await application.execute(query)
    return AreaDemandKwResponse(
        areas_demand_kw_list=[
            AreaDemandKwInfo(
                id=area_demand_kw.id,
                name=area_demand_kw.name,
                demand_kw=[
                    DemandKwInfo(timestamp=demand_kw.timestamp, demand_kw=demand_kw.demand_kw)
                    for demand_kw in area_demand_kw.demand_kw_list
                ],
            )
            for area_demand_kw in areas_demand_kw.areas_demand_kw_list
        ],
        exceeded_demand_kw_list=areas_demand_kw.exceeded_demand_kw_list,
    )
