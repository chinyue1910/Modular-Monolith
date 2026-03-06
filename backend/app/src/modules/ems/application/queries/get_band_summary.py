from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo

import pandas as pd

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository, TimeOfUseRepository
from ...domain.services import TariffClockService
from ..dtos import BandSummaryDto
from ..services import ConsumptionDataProcessor


@dataclass
class GetBandSummaryQuery(Query[list[BandSummaryDto]]):
    dates: list[date] = field(metadata={"description": "日期，格式YYYY-MM-DD"})
    tariff_id: GenericUUID = field(metadata={"description": "電價方案ID"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    datetimes: list[tuple[datetime, datetime]] = field(
        init=False, metadata={"description": "時間範圍"}
    )

    def __post_init__(self):
        self.datetimes = [
            (datetime.combine(day, datetime.min.time()), datetime.combine(day, datetime.max.time()))
            for day in self.dates
        ]


@ems_module.register_handler(GetBandSummaryQuery)
async def get_band_summary(
    query: GetBandSummaryQuery,
    time_of_use_repository: TimeOfUseRepository,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[BandSummaryDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    areas = await area_repository.get_by_ids(query.area_ids)
    energy_cumulative_sensor_tag_ids = {
        sensor_tag.id for area in areas for sensor_tag in area.energy_cumulative_sensor_tags
    }

    if (time_of_use := await time_of_use_repository.get_by_tariff_id(query.tariff_id)) is None:
        raise ApplicationException(f"Tariff with ID {query.tariff_id} not found.")

    tariff = next(tariff for tariff in time_of_use.tariffs if tariff.id == query.tariff_id)

    df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
        sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
        ranges=query.datetimes,
    )

    if df_raw.empty:
        raise ApplicationException(
            "No energy cumulative data found for the specified areas and dates."
        )

    summary: defaultdict[Literal["peak", "shoulder", "off_peak"], dict[str, float]] = defaultdict(
        lambda: {"kwh": 0.0, "price": 0.0}
    )
    for day in query.dates:
        df_min = consumption_data_processor.regularize_minutely_with_flags(
            df_raw=df_raw,
            start=datetime.combine(day, datetime.min.time()),
            end=datetime.combine(day, datetime.max.time()),
            ts_col="timestamp",
            kwh_col="value",
            maximum_interpolation_gap_minutes=30,
            neighbor_padding_minutes=30,
            source_timezone="Asia/Taipei",
            strict_drop=True,
        )

        # 逐分單價(TWD/kWh)
        clock = TariffClockService(time_of_use)
        rate = consumption_data_processor.build_minutely_rate_series(
            clock, pd.DatetimeIndex(df_min.index), tariff
        )

        # 分帶別計算
        bands = pd.Index(
            [
                clock.classify(
                    ts.to_pydatetime().astimezone(ZoneInfo("Asia/Taipei")), tariff=tariff
                )[0]
                for ts in pd.DatetimeIndex(df_min.index)
            ],
            name="band",
        )
        minute_df = pd.DataFrame(
            {"kwh": df_min["kwh_usage"].values, "price": (df_min["kwh_usage"] * rate).values},
            index=bands,
        )
        by_band: dict[Literal["peak", "shoulder", "off_peak"], dict[str, float]] = (  # pyright: ignore[reportAssignmentType]
            minute_df.groupby(level=0)[["kwh", "price"]].sum().to_dict(orient="index")  # pyright: ignore[reportUnknownMemberType]
        )

        for band, band_summary in by_band.items():
            summary[band]["kwh"] += band_summary["kwh"]
            summary[band]["price"] += band_summary["price"]

    return [
        BandSummaryDto(
            band=band, kwh=round(band_data["kwh"], 4), price=round(band_data["price"], 2)
        )
        for band, band_data in summary.items()
    ]
