from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.modules.iot_infra.application.queries import GetPlantNodesQuery
from src.modules.time_of_use.application.queries import (
    GetDemandKwQuery,
    GetHourlyFeePredictQuery,
    GethourlyKwhUsageQuery,
    GetTariffsQuery,
    GetTimeOfUseQuery,
)
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.electricity_usage import (
    AreaInfo,
    DemandKwResponse,
    HourlyFeePredictResponse,
    HourlyKwhUsageResponse,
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
async def get_tariffs(application: ApplicationDep, date: "date"):
    query = GetTariffsQuery(date=date)
    tariffs = await application.execute_query(query)
    return [TariffInfo(**asdict(tariff)) for tariff in tariffs]


@router.get(
    "/time_of_use",
    summary="取得時段方案資訊",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=TimeOfUseResponse,
)
async def get_time_of_use(application: ApplicationDep, date: "date"):
    query = GetTimeOfUseQuery(date=date)
    time_of_use = await application.execute_query(query)
    return TimeOfUseResponse(**asdict(time_of_use))


@router.get(
    "/plants/{plant_id}/areas",
    summary="取得案場區域列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[AreaInfo],
)
async def get_plant_areas(application: ApplicationDep, plant_id: GenericUUID):
    query = GetPlantNodesQuery(plant_id=plant_id, device_type=DeviceTypeEnum.power_meter)
    areas = await application.execute_query(query)
    return [AreaInfo(**asdict(area)) for area in areas]


@router.get(
    "/get_hourly_fee_predict",
    summary="取得每小時電費預測",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[HourlyFeePredictResponse],
)
async def get_hourly_fee_predict(
    application: ApplicationDep,
    date: "date",
    tariff_id: GenericUUID,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetHourlyFeePredictQuery(date=date, tariff_id=tariff_id, area_ids=area_ids)
    hourly_fee_predict = await application.execute_query(query)
    return [
        HourlyFeePredictResponse(timestamp=item.timestamp, price=item.price, band=item.band)
        for item in hourly_fee_predict
    ]


@router.get(
    "/get_hourly_kwh_usage",
    summary="取得每小時用電量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[HourlyKwhUsageResponse],
)
async def get_hourly_kwh_usage(
    application: ApplicationDep,
    date: "date",
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GethourlyKwhUsageQuery(date=date, area_ids=area_ids)
    hourly_kwh_usage = await application.execute_query(query)
    return [
        HourlyKwhUsageResponse(timestamp=item.timestamp, kwh=item.kwh) for item in hourly_kwh_usage
    ]


@router.get(
    "/get_demand_kw",
    summary="取得每15分鐘需量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DemandKwResponse],
)
async def get_demand_kw(
    application: ApplicationDep,
    date: "date",
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetDemandKwQuery(date=date, area_ids=area_ids)
    demand_kw = await application.execute_query(query)
    return [DemandKwResponse(timestamp=item.timestamp, demand_kw=item.kw) for item in demand_kw]
