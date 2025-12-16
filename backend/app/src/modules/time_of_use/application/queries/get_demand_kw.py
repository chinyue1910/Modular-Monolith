from dataclasses import dataclass, field
from datetime import date

import pandas as pd

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..dtos import DemandKwDto
from ..services import ConsumptionDataProcessor


@dataclass
class GetDemandKwQuery(Query[list[DemandKwDto]]):
    date: "date" = field(metadata={"description": "日期，格式YYYY-MM-DD"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    coverage_th: float = field(
        default=0.8, metadata={"description": "需求計算可用覆蓋率門檻，預設0.8"}
    )


@time_of_use_module.add_query_handler(GetDemandKwQuery)
async def get_demand_kw(
    query: GetDemandKwQuery,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    oauth2_provider: OAuth2Provider,
    consumption_data_processor: ConsumptionDataProcessor,
) -> list[DemandKwDto]:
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

    minute_data = await area_repository.get_minute_data_by_sensor_tags(
        sensor_tag_ids=list(energy_cumulative_sensor_tag_ids), dates=[query.date]
    )

    df_raw = pd.DataFrame(minute_data)
    if df_raw.empty:
        raise ApplicationException(
            "No energy cumulative data found for the specified areas and date."
        )

    df_min = consumption_data_processor.regularize_minutely_with_flags(
        df_raw=df_raw,
        day=query.date,
        ts_col="timestamp",
        kwh_col="value",
        maximum_interpolation_gap_minutes=30,
        neighbor_padding_minutes=30,
        source_timezone="Asia/Taipei",
        strict_drop=True,
    )

    # 逐分能量（kWh）
    e_min = df_min["kwh_cum"].diff().fillna(0).clip(lower=0)  # pyright: ignore[reportUnknownMemberType]

    # 每分鐘歸屬的 block 起點
    idx: pd.Index[pd.Timestamp] = df_min.index

    def floor_to_15min(ts: pd.Timestamp) -> pd.Timestamp:
        return ts - pd.Timedelta(
            minutes=ts.minute % 15, seconds=ts.second, microseconds=ts.microsecond
        )

    block_start = pd.to_datetime(idx.map(lambda ts: floor_to_15min(ts)))
    # 每個 block 的結束時刻（用來判帶別）
    block_end = block_start + pd.Timedelta(minutes=15)
    kW_block_series = e_min.groupby(block_end).sum().astype(float) * 4.0  # pyright: ignore[reportUnknownMemberType]

    # 剔除不可用窗口（使用 coverage_th 參數而不是硬編碼）
    usable_count = df_min["usable_for_demand"].groupby(block_end).sum()  # pyright: ignore[reportUnknownMemberType]
    coverage = usable_count / 15.0
    ok_block = coverage >= query.coverage_th
    kW_block_series = kW_block_series.where(ok_block)

    return [
        DemandKwDto(timestamp=ts, kw=kw)
        for ts, kw in zip(pd.DatetimeIndex(kW_block_series.index), kW_block_series.tolist())
    ]
