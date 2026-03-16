from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
import pandas as pd

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..dtos import AreaDemandKwComparisonDto, AreaDemandKwDto, DemandKwDto
from ..services import ConsumptionDataProcessor


@dataclass
class GetDemandKwComparisonQuery(Query[AreaDemandKwComparisonDto]):
    start: datetime = field(metadata={"description": "起始時間"})
    end: datetime = field(metadata={"description": "結束時間"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    coverage_th: float = field(
        default=0.8, metadata={"description": "需求計算可用覆蓋率門檻，預設0.8"}
    )
    aligned_start: datetime = field(init=False, metadata={"description": "對齊15分鐘的起始時間"})
    aligned_end: datetime = field(init=False, metadata={"description": "對齊15分鐘的結束時間"})

    def __post_init__(self):
        self.aligned_start = pd.Timestamp(self.start).ceil("15min").to_pydatetime()
        self.aligned_end = (
            (pd.Timestamp(self.end) - pd.Timedelta(minutes=15)).floor("15min").to_pydatetime()
        )


@ems_module.register_handler(GetDemandKwComparisonQuery)
async def get_demand_kw_comparison(
    query: GetDemandKwComparisonQuery,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> AreaDemandKwComparisonDto:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    if len({plant.id for plant in plants if set(query.area_ids) & set(plant.area_ids)}) > 1:
        raise ApplicationException("All areas must belong to the same plant.", status_code=400)

    areas_demand_kw: list[AreaDemandKwDto] = []
    demand_kw_per_timestamp = pd.Series(
        data=0,
        index=pd.date_range(
            query.aligned_start, query.aligned_end, freq="15min", inclusive="both", tz="Asia/Taipei"
        ),
        dtype=float,
    )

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
        demand_kw_per_timestamp = demand_kw_per_timestamp.add(demand_kw_block_series)

        areas_demand_kw.append(
            AreaDemandKwDto(
                id=area.id,
                name=area.name,
                demand_kw_list=[
                    DemandKwDto(
                        timestamp=ts,
                        demand_kw=kw if pd.notna(kw) else None,
                        kwh=kwh_block_series[ts],
                    )
                    for ts, kw in demand_kw_block_series.items()
                    if isinstance(ts, pd.Timestamp)
                ],
            )
        )

    plant = next(plant for plant in plants if len(set(query.area_ids) - set(plant.area_ids)) == 0)

    if not plant.contracted_demands:
        return AreaDemandKwComparisonDto(
            areas_demand_kw_list=areas_demand_kw,
            exceeded_demand_kw_list=[],
        )

    sorted_demands = sorted(plant.contracted_demands, key=lambda x: x.effective_date)
    demand_values = np.array([cd.value for cd in sorted_demands])
    indices = (
        np.searchsorted(
            pd.DatetimeIndex([cd.effective_date for cd in sorted_demands]),
            pd.DatetimeIndex(demand_kw_per_timestamp.index).normalize(),
            side="right",
        )
        - 1
    )
    indices = np.clip(indices, 0, None)
    contracted_kw_array = np.where(
        indices >= 0,
        np.array(demand_values)[indices],
        np.nan,
    )
    contracted_kw_series = pd.Series(contracted_kw_array, index=demand_kw_per_timestamp.index)
    # 比對超約
    over_contract_mask = demand_kw_per_timestamp > contracted_kw_series

    return AreaDemandKwComparisonDto(
        areas_demand_kw_list=areas_demand_kw,
        exceeded_demand_kw_list=[
            ts.to_pydatetime()
            for ts in demand_kw_per_timestamp[over_contract_mask].index
            if isinstance(ts, pd.Timestamp)
        ],
    )
