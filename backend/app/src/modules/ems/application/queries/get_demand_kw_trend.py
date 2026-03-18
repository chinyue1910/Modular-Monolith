from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, cast, Any

import numpy as np
import pandas as pd
from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..dtos import DemandKwDto, AreaDemandKwTrendDto
from ..services import ConsumptionDataProcessor


_GROUP_TYPE_FREQ = {"quarters": "15min", "hours": "1h", "days": "1d"}


@dataclass
class GetDemandKwTrendQuery(Query[list[AreaDemandKwTrendDto]]):
    start: datetime = field(metadata={"description": "起始時間"})
    end: datetime = field(metadata={"description": "結束時間"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    coverage_th: float = field(
        default=0.8, metadata={"description": "需求計算可用覆蓋率門檻，預設0.8"}
    )
    group_type: Literal["quarters", "hours", "days"] = field(
        default="quarters", metadata={"description": "分組方式"}
    )
    aligned_start: datetime = field(init=False, metadata={"description": "對齊15分鐘的起始時間"})
    aligned_end: datetime = field(init=False, metadata={"description": "對齊15分鐘的結束時間"})

    def __post_init__(self):
        self.aligned_start = pd.Timestamp(self.start).ceil("15min").to_pydatetime()
        self.aligned_end = (
            (pd.Timestamp(self.end) - pd.Timedelta(minutes=15)).floor("15min").to_pydatetime()
        )


@ems_module.register_handler(GetDemandKwTrendQuery)
async def get_demand_kw_trend(
    query: GetDemandKwTrendQuery,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[AreaDemandKwTrendDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException("Some area IDs do not belong to the plant.", status_code=403)

    full_range = pd.date_range(
        query.aligned_start,
        query.aligned_end,
        freq=_GROUP_TYPE_FREQ[query.group_type],
        inclusive="both",
        tz="Asia/Taipei",
    )

    empty_kw_list = [DemandKwDto(timestamp=ts, demand_kw=None, kwh=None) for ts in full_range]

    result: list[AreaDemandKwTrendDto] = []

    areas = await area_repository.get_by_ids(query.area_ids)
    for area in areas:
        energy_cumulative_sensor_tag_ids = {
            sensor_tag.id for sensor_tag in area.energy_cumulative_sensor_tags
        }

        df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
            sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
            ranges=[(query.start, query.end)],
        )

        if df_raw.empty:
            result.append(
                AreaDemandKwTrendDto(id=area.id, name=area.name, demand_kw_list=empty_kw_list)
            )
            continue

        df_min = consumption_data_processor.regularize_minutely_with_flags(
            df_raw=df_raw,
            start=query.aligned_start,
            end=query.aligned_end,
            ts_col="timestamp",
            kwh_col="value",
            maximum_interpolation_gap_minutes=30,
            neighbor_padding_minutes=30,
            source_timezone="Asia/Taipei",
            strict_drop=True,
        )

        kwh_block_series = (
            df_min["kwh_usage"].resample("15min", closed="left", label="left").sum().astype(float)
        )

        # 剔除不可用窗口（使用 coverage_th 參數而不是硬編碼）
        usable_count = (
            df_min["usable_for_demand"].resample("15min", closed="left", label="left").sum()
        )
        coverage = usable_count / 15.0
        ok_block = coverage >= query.coverage_th
        demand_kw_block_series = kwh_block_series.mul(4.0).where(ok_block)

        period_demand_kw = (
            demand_kw_block_series.resample(
                _GROUP_TYPE_FREQ[query.group_type], label="left", closed="left"
            )
            .max()
            .reindex(full_range)
            .astype(float)
        )
        period_kwh = (
            df_min["kwh_usage"]
            .resample(_GROUP_TYPE_FREQ[query.group_type], label="left", closed="left")
            .sum()
            .reindex(full_range)
            .astype(float)
        )

        period_df = pd.DataFrame(
            {"demand_kw": period_demand_kw, "kwh": period_kwh},
            index=full_range,
        )

        result.append(
            AreaDemandKwTrendDto(
                id=area.id,
                name=area.name,
                demand_kw_list=[
                    DemandKwDto(
                        timestamp=row.Index.to_pydatetime(),
                        demand_kw=float(cast(Any, row.demand_kw))
                        if pd.notna(row.demand_kw)
                        else None,
                        kwh=float(cast(Any, row.kwh)) if pd.notna(row.kwh) else None,
                    )
                    for row in period_df.sort_index().itertuples()
                    if isinstance(row.Index, pd.Timestamp)
                ],
            )
        )

    return result
