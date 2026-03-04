from dataclasses import dataclass, field
from datetime import date
from typing import Literal

import pandas as pd
from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..dtos import KwhUsageDto
from ..services import ConsumptionDataProcessor

_GROUP_TYPE_FREQ = {"minutes": "1min", "quarters": "15min", "hours": "1h"}


@dataclass
class GetKwhUsageTrendQuery(Query[list[KwhUsageDto]]):
    date: "date" = field(metadata={"description": "日期，格式YYYY-MM-DD"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    group_type: Literal["minutes", "quarters", "hours"] = field(
        default="minutes", metadata={"description": "分組方式"}
    )


@ems_module.register_handler(GetKwhUsageTrendQuery)
async def get_kwh_usage_trend(
    query: GetKwhUsageTrendQuery,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[KwhUsageDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    areas = await area_repository.get_descendants(query.area_ids)
    energy_cumulative_sensor_tag_ids = {
        sensor_tag.id for area in areas for sensor_tag in area.energy_cumulative_sensor_tags
    }

    df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
        sensor_tag_ids=list(energy_cumulative_sensor_tag_ids), dates=[query.date]
    )

    if df_raw.empty:
        raise ApplicationException(
            "No energy cumulative data found for the specified areas and dates."
        )

    df_min = consumption_data_processor.regularize_minutely_with_flags(
        df_raw=df_raw,
        start_date=query.date,
        end_date=query.date,
        ts_col="timestamp",
        kwh_col="value",
        maximum_interpolation_gap_minutes=30,
        neighbor_padding_minutes=30,
        source_timezone="Asia/Taipei",
        strict_drop=True,
    )

    # 逐分用電(kWh/min)
    e_min = df_min["kwh_cum"].diff().fillna(0).clip(lower=0)  # pyright: ignore[reportUnknownMemberType]

    # 每小時電費（曲線用）
    kwh_hourly = (
        e_min.resample(_GROUP_TYPE_FREQ[query.group_type], label="right", closed="right")
        .sum()
        .astype(float)
    )

    return [
        KwhUsageDto(timestamp=ts.to_pydatetime(), kwh=kwh)
        for ts, kwh in zip(pd.DatetimeIndex(kwh_hourly.index), kwh_hourly.tolist())
    ]
