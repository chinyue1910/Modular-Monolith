from collections import defaultdict
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.modules.iot_infra.application.queries import GetPlantNodesQuery, GetPlantDevicesQuery
from src.modules.ems.application.queries import (
    GetDemandKwTrendQuery,
    GetFeePredictQuery,
    GetTariffsQuery,
    GetTimeOfUseQuery,
)
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.electricity_usage_analysis import (
    AreaInfo,
    DemandKwResponse,
    HourlyFeePredictResponse,
    TariffInfo,
    TimeOfUseResponse,
)

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/tariffs",
    summary="取得電價方案列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[TariffInfo],
)
async def get_tariffs(application: ApplicationDep, timestamp: date):
    query = GetTariffsQuery(timestamp=timestamp)
    tariffs = await application.execute(query)
    return [TariffInfo(**asdict(tariff)) for tariff in tariffs]


@router.get(
    "/time_of_use",
    summary="取得時段方案資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=TimeOfUseResponse,
)
async def get_time_of_use(application: ApplicationDep, timestamp: date):
    query = GetTimeOfUseQuery(timestamp=timestamp)
    time_of_use = await application.execute(query)
    return TimeOfUseResponse(**asdict(time_of_use))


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
    "/get_hourly_fee_predict",
    summary="取得每小時電費預測",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[HourlyFeePredictResponse],
)
async def get_hourly_fee_predict(
    application: ApplicationDep,
    timestamp: date,
    tariff_id: GenericUUID,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetFeePredictQuery(
        start_date=date, end_date=date, tariff_id=tariff_id, area_ids=area_ids, group_type="hours"
    )
    hourly_fee_predict = await application.execute(query)
    return [
        HourlyFeePredictResponse(timestamp=item.timestamp, price=item.price, band=item.band)
        for item in hourly_fee_predict
    ]


@router.get(
    "/get_demand_kw",
    summary="取得每小時需量以及用電量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DemandKwResponse],
)
async def get_demand_kw(
    application: ApplicationDep,
    timestamp: date,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetDemandKwTrendQuery(
        start_at=datetime.combine(date, datetime.min.time()),
        end_at=datetime.combine(date, datetime.max.time()),
        area_ids=area_ids,
        group_type="hours",
    )
    areas_demand_kw = await application.execute(query)
    mapping: dict[datetime, dict[str, float | None]] = defaultdict(
        lambda: {"demand_kw": None, "kwh": None}
    )
    for area_demand_kw in areas_demand_kw:
        for demand_kw in area_demand_kw.demand_kw_list:
            if demand_kw.demand_kw is not None:
                mapping[demand_kw.timestamp]["demand_kw"] = max(
                    mapping[demand_kw.timestamp]["demand_kw"] or 0,
                    demand_kw.demand_kw,
                )
            if demand_kw.kwh is not None:
                mapping[demand_kw.timestamp]["kwh"] = (
                    mapping[demand_kw.timestamp]["kwh"] or 0
                ) + demand_kw.kwh
    return [
        DemandKwResponse(timestamp=timestamp, demand_kw=value["demand_kw"], kwh=value["kwh"])
        for timestamp, value in sorted(mapping.items())
    ]
