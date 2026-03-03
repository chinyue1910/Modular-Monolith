from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

import pandas as pd
from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..services import ConsumptionDataProcessor
from ..dtos import AreaKwhTotalUsageDto

_GROUP_TYPE_FREQ = {"days": "1D", "months": "1M"}


@dataclass
class GetKwhTotalUsageQuery(Query[list[AreaKwhTotalUsageDto]]):
    start: date = field(metadata={"description": "起始日期"})
    end: date = field(metadata={"description": "結束日期"})
    start_datetime: datetime = field(init=False, metadata={"description": "起始時間"})
    end_datetime: datetime = field(init=False, metadata={"description": "結束時間"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})
    group_type: Literal["days", "months"] = field(
        default="days", metadata={"description": "分組方式"}
    )

    def __post_init__(self):
        self.start_datetime = datetime.combine(self.start, datetime.min.time())
        self.end_datetime = datetime.combine(self.end, datetime.max.time())


@ems_module.register_handler(GetKwhTotalUsageQuery)
async def get_kwh_total_usage(
    query: GetKwhTotalUsageQuery,
    plant_repository: PlantRepository,
    area_repository: AreaRepository,
    consumption_data_processor: ConsumptionDataProcessor,
    current_user: CurrentUser,
) -> list[AreaKwhTotalUsageDto]:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(query.area_ids) - {area_id for plant in plants for area_id in plant.area_ids}:
        raise ApplicationException(
            "Some area IDs do not belong to the current user.", status_code=403
        )

    result: list[AreaKwhTotalUsageDto] = []

    for area_id in query.area_ids:
        areas = await area_repository.get_descendants([area_id])
        area = next(area for area in areas if area.id == area_id)
        energy_cumulative_sensor_tag_ids = {
            sensor_tag.id for area in areas for sensor_tag in area.energy_cumulative_sensor_tags
        }
        kwh_usage = await consumption_data_processor.get_minute_data_by_sensor_tags(
            sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
            dates=[
                query.start_datetime.date(),
                query.end_datetime.date(),
            ],
        )
        result.append(AreaKwhTotalUsageDto(id=area_id, name=area.name, kwh=kwh_usage))

    return result
