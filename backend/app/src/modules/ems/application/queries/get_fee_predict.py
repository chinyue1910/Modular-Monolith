from dataclasses import dataclass, field
from datetime import date
from typing import Literal

import pandas as pd

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository, TimeOfUseRepository
from ..dtos import HourlyFeePredictDto
from ..services import ConsumptionDataProcessor
from ...domain.services import TariffClockService


# group_type 對應 pandas resample 頻率
_GROUP_TYPE_FREQ: dict[str, str] = {
    "quarters": "15min",
    "hours": "h",
}


@dataclass
class GetFeePredictQuery(Query[list[HourlyFeePredictDto]]):
    date: "date" = field(metadata={"description": "日期，格式YYYY-MM-DD"})
    tariff_id: GenericUUID = field(metadata={"description": "電價方案ID"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    group_type: Literal["quarters", "hours"] = field(
        default="quarters", metadata={"description": "分組方式"}
    )


@ems_module.register_handler(GetFeePredictQuery)
async def get_fee_predict(
    query: GetFeePredictQuery,
    time_of_use_repository: TimeOfUseRepository,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[HourlyFeePredictDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    areas = await area_repository.get_descendants(query.area_ids)
    energy_cumulative_sensor_tag_ids = {
        sensor_tag.id for area in areas for sensor_tag in area.energy_cumulative_sensor_tags
    }

    if (time_of_use := await time_of_use_repository.get_by_tariff_id(query.tariff_id)) is None:
        raise ApplicationException(f"Tariff with ID {query.tariff_id} not found.")

    tariff = next(tariff for tariff in time_of_use.tariffs if tariff.id == query.tariff_id)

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

    # 逐分單價(TWD/kWh)
    clock = TariffClockService(time_of_use)
    e_min = df_min["kwh_cum"].diff().fillna(0).clip(lower=0).astype(float)  # pyright: ignore[reportUnknownMemberType]
    rate = consumption_data_processor.build_minutely_rate_series(
        clock, pd.DatetimeIndex(df_min.index), tariff
    )

    # 每小時電費（曲線用）
    price = (
        (e_min * rate)
        .resample(_GROUP_TYPE_FREQ[query.group_type], label="left", closed="left")
        .sum()
    )

    # 計算每小時的時段標籤
    # 使用每小時的第一個分鐘來判斷該小時的時段
    bands: list[Literal["peak", "shoulder", "off_peak"]] = []
    for ts in price.index:
        # 使用 clock 的 classify 方法來判斷時段
        band, _ = clock.classify(ts, tariff)
        bands.append(band)

    return [
        HourlyFeePredictDto(timestamp=ts.to_pydatetime(), price=price, band=band)
        for ts, price, band in zip(pd.DatetimeIndex(price.index), price.tolist(), bands)
    ]
