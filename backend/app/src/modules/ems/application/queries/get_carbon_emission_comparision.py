from dataclasses import dataclass, field
from datetime import date, datetime

import pandas as pd

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import PlantRepository
from ..services import ConsumptionDataProcessor
from ..dtos import AreaCarbonEmissionDto


@dataclass
class GetCarbonEmissionComparisionQuery(Query[list[AreaCarbonEmissionDto]]):
    start_date: date = field(metadata={"description": "起始日期"})
    end_date: date = field(metadata={"description": "結束日期"})
    start_at: datetime = field(init=False, metadata={"description": "起始時間"})
    end_at: datetime = field(init=False, metadata={"description": "結束時間"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})

    def __post_init__(self):
        self.start_at = datetime.combine(self.start_date, datetime.min.time())
        self.end_at = datetime.combine(self.end_date, datetime.max.time())


@ems_module.register_handler(GetCarbonEmissionComparisionQuery)
async def get_carbon_emission_comparision(
    query: GetCarbonEmissionComparisionQuery,
    plant_repository: PlantRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[AreaCarbonEmissionDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area.id for plant in plants for area in plant.areas}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    result: list[AreaCarbonEmissionDto] = []

    areas = [area for plant in plants for area in plant.areas if area.id in query.area_ids]
    for area in areas:
        energy_cumulative_sensor_tag_ids = {
            sensor_tag.id for sensor_tag in area.energy_cumulative_sensor_tags
        }
        df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
            sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
            ranges=[(query.start_at, query.end_at)],
        )
        if df_raw.empty:
            result.append(AreaCarbonEmissionDto(id=area.id, name=area.name, co2=0))
            continue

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

        plant = next(plant for plant in plants if area.id in [area.id for area in plant.areas])

        if not len(plant.carbon_emission_factors):
            result.append(AreaCarbonEmissionDto(id=area.id, name=area.name, co2=0))
            continue

        full_range = pd.date_range(
            query.start_at,
            query.end_at,
            freq="D",
            inclusive="both",
            tz="Asia/Taipei",
        )

        factor_map = pd.Series(
            data=[
                float(carbon_emission_factor.factor)
                for carbon_emission_factor in plant.carbon_emission_factors
            ],
            index=pd.to_datetime(
                [
                    carbon_emission_factor.effective_date
                    for carbon_emission_factor in plant.carbon_emission_factors
                ]
            ).tz_localize("Asia/Taipei"),
        ).sort_index()

        carbon_emission_series = factor_map.reindex(full_range.normalize(), method="ffill")
        carbon_emission_series.index = full_range

        kwh_block_series = df_min["kwh_usage"].resample("1D").sum().astype(float)

        co2_series = kwh_block_series.mul(carbon_emission_series)

        result.append(AreaCarbonEmissionDto(id=area.id, name=area.name, co2=co2_series.sum()))

    return result
