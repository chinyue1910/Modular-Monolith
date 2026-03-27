from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.modules.iot_infra.application.queries import GetPlantNodesQuery, GetPlantDevicesQuery
from src.modules.ems.application.queries import GetBandSummaryQuery, GetTariffsQuery
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.electricity_band_comparison import AreaInfo, BandSummaryResponse, TariffInfo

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
    "/get_band_summary",
    summary="取得分時電價用電量與費用彙總",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[BandSummaryResponse],
)
async def get_band_summary(
    application: ApplicationDep,
    dates: Annotated[list[date], Query(min_length=1)],
    tariff_id: GenericUUID,
    area_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetBandSummaryQuery(dates=dates, tariff_id=tariff_id, area_ids=area_ids)
    band_summary = await application.execute(query)
    return [
        BandSummaryResponse(band=item.band, total_kwh=item.kwh, total_price=item.price)
        for item in band_summary
    ]
