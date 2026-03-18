from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..dtos import KwhUsageDto, AreaKwhUsageTrendDto
from ..services import ConsumptionDataProcessor
import pandas as pd

_GROUP_TYPE_FREQ = {"hours": "1h", "days": "1D", "months": "1ME"}


@dataclass
class GetKwhUsageTrendQuery(Query[list[AreaKwhUsageTrendDto]]):
    start: date = field(metadata={"description": "起始日期"})
    end: date = field(metadata={"description": "結束日期"})
    start_datetime: datetime = field(init=False, metadata={"description": "起始時間"})
    end_datetime: datetime = field(init=False, metadata={"description": "結束時間"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    group_type: Literal["hours", "days", "months"] = field(
        default="hours", metadata={"description": "分組方式"}
    )

    def __post_init__(self):
        self.start_datetime = datetime.combine(self.start, datetime.min.time())
        self.end_datetime = datetime.combine(self.end, datetime.max.time())


@ems_module.register_handler(GetKwhUsageTrendQuery)
async def get_kwh_usage_trend(
    query: GetKwhUsageTrendQuery,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[AreaKwhUsageTrendDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    result: list[AreaKwhUsageTrendDto] = []

    areas = await area_repository.get_by_ids(query.area_ids)
    for area in areas:
        energy_cumulative_sensor_tag_ids = {
            sensor_tag.id for sensor_tag in area.energy_cumulative_sensor_tags
        }

        df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
            sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
            ranges=[(query.start_datetime, query.end_datetime)],
        )

        if df_raw.empty:
            raise ApplicationException(
                "No energy cumulative data found for the specified areas and dates."
            )

        df_min = consumption_data_processor.regularize_minutely_with_flags(
            df_raw=df_raw,
            start=query.start_datetime,
            end=query.end_datetime,
            ts_col="timestamp",
            kwh_col="value",
            maximum_interpolation_gap_minutes=30,
            neighbor_padding_minutes=30,
            source_timezone="Asia/Taipei",
            strict_drop=True,
        )

        freq = _GROUP_TYPE_FREQ[query.group_type]
        grouped = df_min["kwh_usage"].resample(freq).sum().astype(float)

        result.append(
            AreaKwhUsageTrendDto(
                id=area.id,
                name=area.name,
                kwh_list=[
                    KwhUsageDto(timestamp=ts.to_pydatetime(), kwh=kwh)
                    for ts, kwh in grouped.sort_index().items()
                    if isinstance(ts, pd.Timestamp)
                ],
            )
        )

    return result
