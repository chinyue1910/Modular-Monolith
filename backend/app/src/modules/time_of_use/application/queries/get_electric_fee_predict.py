from dataclasses import dataclass, field
from datetime import date

from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.queries import Query

from ...domain.repositories import TimeOfUseRepository, PlantRepository, AreaRepository
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.authentication.application.providers import OAuth2Provider
import pandas as pd
from ..helpers import regularize_minutely_with_flags


@dataclass
class GetElectricFeePredict(Query):
    date: "date" = field(metadata={"description": "日期，格式YYYY-MM-DD"})
    tariff_id: GenericUUID = field(metadata={"description": "電價方案ID"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})


@time_of_use_module.add(GetElectricFeePredict)
async def get_electric_fee_predict(
    query: GetElectricFeePredict,
    time_of_use_repository: TimeOfUseRepository,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    oauth2_provider: OAuth2Provider,
):
    current_user = await oauth2_provider.get_current_user()
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    areas = await area_repository.get_by_ids(query.area_ids)
    energy_cumulative_sensor_tag_ids = {
        sensor_tag.id
        for area in areas
        for sensor_tag in area.sensor_tags
        if sensor_tag.data_type == "energy_cumulative"
    }

    time_of_use = await time_of_use_repository.get_by_tariff_id(query.tariff_id)
    if not time_of_use:
        raise ApplicationException(f"Tariff with ID {query.tariff_id} not found.")

    tariff = next(tariff for tariff in time_of_use.tariffs if tariff.id == query.tariff_id)

    minute_data = await area_repository.get_minute_data_by_sensor_tags(
        sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
        start_date=query.date,
        end_date=query.date,
    )

    df_raw = pd.DataFrame(minute_data)
    df_min = regularize_minutely_with_flags(
        df_raw=df_raw,
        day=query.date,
        ts_col="timestamp",
        kwh_col="value",
        maximum_interpolation_gap_minutes=30,
        neighbor_padding_minutes=30,
        source_timezone="Asia/Taipei",
        strict_drop=True,
    )

    # 逐分用電(kWh/min)與逐分單價(TWD/kWh)
    e_min = df_min["kwh_cum"].diff().fillna(0).clip(lower=0)