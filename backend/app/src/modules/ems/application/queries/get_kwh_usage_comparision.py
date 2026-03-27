from dataclasses import dataclass, field
from datetime import date, datetime

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import PlantRepository
from ..services import ConsumptionDataProcessor
from ..dtos import AreaKwhTotalUsageDto


@dataclass
class GetKwhUsageComparisionQuery(Query[list[AreaKwhTotalUsageDto]]):
    start_date: date = field(metadata={"description": "起始日期"})
    end_date: date = field(metadata={"description": "結束日期"})
    start_at: datetime = field(init=False, metadata={"description": "起始時間"})
    end_at: datetime = field(init=False, metadata={"description": "結束時間"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})

    def __post_init__(self):
        self.start_at = datetime.combine(self.start_date, datetime.min.time())
        self.end_at = datetime.combine(self.end_date, datetime.max.time())


@ems_module.register_handler(GetKwhUsageComparisionQuery)
async def get_kwh_usage_comparision(
    query: GetKwhUsageComparisionQuery,
    plant_repository: PlantRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[AreaKwhTotalUsageDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area.id for plant in plants for area in plant.areas}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    result: list[AreaKwhTotalUsageDto] = []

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
            result.append(AreaKwhTotalUsageDto(id=area.id, name=area.name, kwh=0))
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

        result.append(
            AreaKwhTotalUsageDto(id=area.id, name=area.name, kwh=df_min["kwh_usage"].sum())
        )

    return result
