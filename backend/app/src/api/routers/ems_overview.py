from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from src.modules.iot_infra.application.queries import GetPlantDevicesQuery
from src.modules.ems.application.queries import (
    GetKwhUsageTrendQuery,
    GetDemandKwTrendQuery,
    GetPlantContractedDemandsQuery,
    GetKwhUsageComparisionQuery,
    GetCarbonEmissionComparisionQuery,
)
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.ems_overview import (
    DeviceInfo,
    DeviceKwhUsageTrend,
    KwhUsage,
    DeviceDemandKwTrend,
    DemandKw,
    DeviceKwhTotalUsage,
    DeviceCarbonEmission,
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
    query = GetPlantDevicesQuery(plant_id=plant_id, device_type=DeviceTypeEnum.power_meter)
    devices = await application.execute(query)
    return [DeviceInfo(**asdict(device)) for device in devices]


@router.get(
    "/get_devices_carbon_emission_comparison",
    summary="取得設備碳排放量比較",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceCarbonEmission],
)
async def get_devices_carbon_emission_comparison(
    application: ApplicationDep,
    start_date: date,
    end_date: date,
    device_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetCarbonEmissionComparisionQuery(
        start_date=start_date, end_date=end_date, area_ids=device_ids
    )
    devices_carbon_emission = await application.execute(query)
    return [
        DeviceCarbonEmission(
            id=device_carbon_emission.id,
            name=device_carbon_emission.name,
            co2=device_carbon_emission.co2,
        )
        for device_carbon_emission in devices_carbon_emission
    ]


@router.get(
    "/get_devices_kwh_usage_comparison",
    summary="取得設備用電量比較",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceKwhTotalUsage],
)
async def get_devices_kwh_usage_comparison(
    application: ApplicationDep,
    start_date: date,
    end_date: date,
    device_ids: Annotated[list[GenericUUID], Query(min_length=1)],
):
    query = GetKwhUsageComparisionQuery(
        start_date=start_date, end_date=end_date, area_ids=device_ids
    )
    devices_kwh = await application.execute(query)
    return [
        DeviceKwhTotalUsage(id=device_kwh.id, name=device_kwh.name, kwh=device_kwh.kwh)
        for device_kwh in devices_kwh
    ]


@router.get(
    "/get_devices_demand_kw_trend",
    summary="取得設備用電需量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceDemandKwTrend],
)
async def get_devices_demand_kw_trend(
    application: ApplicationDep,
    start_date: date,
    end_date: date,
    device_ids: Annotated[list[GenericUUID], Query(min_length=1)],
    range_type: Literal["hours", "days"],
):
    query = GetDemandKwTrendQuery(
        start_at=datetime.combine(start_date, datetime.min.time()),
        end_at=datetime.combine(end_date, datetime.max.time()),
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


@router.get(
    "/plants/{plant_id}/contracted_demands",
    summary="取得案場契約需量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DemandKw],
)
async def get_plant_contracted_demands(
    application: ApplicationDep, plant_id: GenericUUID, start_date: date, end_date: date
):
    query = GetPlantContractedDemandsQuery(
        plant_id=plant_id,
        start_at=datetime.combine(start_date, datetime.min.time()),
        end_at=datetime.combine(end_date, datetime.max.time()),
        group_type="days",
    )
    plant_contracted_demands = await application.execute(query)
    return [
        DemandKw(
            timestamp=plant_contracted_demand.timestamp,
            demand_kw=plant_contracted_demand.demand_kw,
        )
        for plant_contracted_demand in plant_contracted_demands
    ]


@router.get(
    "/get_devices_kwh_usage_trend",
    summary="取得設備用電量",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=list[DeviceKwhUsageTrend],
)
async def get_devices_kwh_usage_trend(
    application: ApplicationDep,
    start_date: date,
    end_date: date,
    device_ids: Annotated[list[GenericUUID], Query(min_length=1)],
    range_type: Literal["hours", "days"],
):
    query = GetKwhUsageTrendQuery(
        start_date=start_date, end_date=end_date, area_ids=device_ids, group_type=range_type
    )
    devices_kwh = await application.execute(query)
    return [
        DeviceKwhUsageTrend(
            id=device_kwh.id,
            name=device_kwh.name,
            kwh_list=[KwhUsage(**asdict(kwh_usage)) for kwh_usage in device_kwh.kwh_list],
        )
        for device_kwh in devices_kwh
    ]
