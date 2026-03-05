from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Literal

import pandas as pd
from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..dtos import DemandKwDto
from ..services import ConsumptionDataProcessor


_GROUP_TYPE_FREQ = {"quarters": "15min", "hours": "1h"}


@dataclass
class GetDemandKwQuery(Query[list[DemandKwDto]]):
    start_date: date = field(metadata={"description": "起始日期"})
    end_date: date = field(metadata={"description": "結束日期"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    coverage_th: float = field(
        default=0.8, metadata={"description": "需求計算可用覆蓋率門檻，預設0.8"}
    )
    group_type: Literal["quarters", "hours"] = field(
        default="quarters", metadata={"description": "分組方式"}
    )


@ems_module.register_handler(GetDemandKwQuery)
async def get_demand_kw(
    query: GetDemandKwQuery,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[DemandKwDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    areas = await area_repository.get_by_ids(query.area_ids)
    energy_cumulative_sensor_tag_ids = {
        sensor_tag.id for area in areas for sensor_tag in area.energy_cumulative_sensor_tags
    }

    df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
        sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
        dates=[
            query.start_date + timedelta(days=i)
            for i in range((query.end_date - query.start_date).days + 1)
        ],
    )

    if df_raw.empty:
        raise ApplicationException(
            "No energy cumulative data found for the specified areas and dates."
        )

    df_min = consumption_data_processor.regularize_minutely_with_flags(
        df_raw=df_raw,
        start_date=query.start_date,
        end_date=query.end_date,
        ts_col="timestamp",
        kwh_col="value",
        maximum_interpolation_gap_minutes=30,
        neighbor_padding_minutes=30,
        source_timezone="Asia/Taipei",
        strict_drop=True,
    )

    kW_block_series = (
        df_min["kwh_usage"].resample("15min", closed="left", label="left").sum().astype(float) * 4.0
    )

    # 剔除不可用窗口（使用 coverage_th 參數而不是硬編碼）
    usable_count = df_min["usable_for_demand"].resample("15min", closed="left", label="left").sum()
    coverage = usable_count / 15.0
    ok_block = coverage >= query.coverage_th
    kW_block_series = kW_block_series.where(ok_block)

    period_kwh = (
        df_min["kwh_usage"]
        .resample(_GROUP_TYPE_FREQ[query.group_type], label="left", closed="left")
        .sum()
        .astype(float)
    )

    return [
        DemandKwDto(timestamp=ts, kw=kw, kwh=period_kwh[ts])
        for ts, kw in kW_block_series.resample(
            _GROUP_TYPE_FREQ[query.group_type], label="left", closed="left"
        )
        .max()
        .items()
        if isinstance(ts, pd.Timestamp)
    ]
