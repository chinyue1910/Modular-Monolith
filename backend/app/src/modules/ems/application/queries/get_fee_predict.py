from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

import pandas as pd

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import PlantRepository, TimeOfUseRepository
from ..dtos import FeePredictDto
from ..services import ConsumptionDataProcessor


# group_type 對應 pandas resample 頻率
_GROUP_TYPE_FREQ: dict[str, str] = {
    "quarters": "15min",
    "hours": "h",
}


@dataclass
class GetFeePredictQuery(Query[list[FeePredictDto]]):
    start_date: date = field(metadata={"description": "起始日期"})
    end_date: date = field(metadata={"description": "結束日期"})
    start_at: datetime = field(init=False, metadata={"description": "起始時間"})
    end_at: datetime = field(init=False, metadata={"description": "結束時間"})
    tariff_id: GenericUUID = field(metadata={"description": "電價方案ID"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    group_type: Literal["quarters", "hours"] = field(
        default="quarters", metadata={"description": "分組方式"}
    )

    def __post_init__(self):
        self.start_at = datetime.combine(self.start_date, datetime.min.time())
        self.end_at = datetime.combine(self.end_date, datetime.max.time())


@ems_module.register_handler(GetFeePredictQuery)
async def get_fee_predict(
    query: GetFeePredictQuery,
    time_of_use_repository: TimeOfUseRepository,
    plant_repository: PlantRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[FeePredictDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area.id for plant in plants for area in plant.areas}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    areas = [area for plant in plants for area in plant.areas if area.id in query.area_ids]
    energy_cumulative_sensor_tag_ids = {
        sensor_tag.id for area in areas for sensor_tag in area.energy_cumulative_sensor_tags
    }

    if (time_of_use := await time_of_use_repository.get_by_tariff_id(query.tariff_id)) is None:
        raise ApplicationException(f"Tariff with ID {query.tariff_id} not found.")

    tariff = next(tariff for tariff in time_of_use.tariffs if tariff.id == query.tariff_id)

    df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
        sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
        ranges=[(query.start_at, query.end_at)],
    )

    if df_raw.empty:
        raise ApplicationException(
            "No energy cumulative data found for the specified areas and dates."
        )

    df_min = consumption_data_processor.regularize_minutely_with_flags(
        df_raw=df_raw,
        start_at=query.start_at,
        end_at=query.end_at,
        ts_col="timestamp",
        kwh_col="value",
        maximum_interpolation_gap_minutes=30,
        neighbor_padding_minutes=30,
        source_timezone="Asia/Taipei",
        strict_drop=True,
    )

    rate = consumption_data_processor.build_minutely_rate_series(
        pd.DatetimeIndex(df_min.index), tariff
    )

    price = (
        (df_min["kwh_usage"] * rate)
        .resample(_GROUP_TYPE_FREQ[query.group_type], label="left", closed="left")
        .sum()
    )

    bands: list[Literal["peak", "shoulder", "off_peak"]] = [
        tariff.get_band_type(ts) for ts in price.index
    ]

    return [
        FeePredictDto(timestamp=ts, price=price, band=band)
        for ts, price, band in zip(price.index, price.values, bands)
        if isinstance(ts, pd.Timestamp)
    ]
