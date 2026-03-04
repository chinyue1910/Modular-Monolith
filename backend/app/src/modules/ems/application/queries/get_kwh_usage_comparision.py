from dataclasses import dataclass, field
from datetime import date, timedelta

from src.modules.ems.application import ems_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import AreaRepository, PlantRepository
from ..services import ConsumptionDataProcessor
from ..dtos import AreaKwhTotalUsageDto


@dataclass
class GetKwhUsageComparisionQuery(Query[list[AreaKwhTotalUsageDto]]):
    start: date = field(metadata={"description": "起始日期"})
    end: date = field(metadata={"description": "結束日期"})
    area_ids: list[GenericUUID] = field(metadata={"description": "區域ID列表"})


@ems_module.register_handler(GetKwhUsageComparisionQuery)
async def get_kwh_usage_comparision(
    query: GetKwhUsageComparisionQuery,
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

    areas = await area_repository.get_by_ids(query.area_ids)
    for area in areas:
        energy_cumulative_sensor_tag_ids = {sensor_tag.id for sensor_tag in area.sensor_tags}
        df_raw = await consumption_data_processor.get_minute_data_by_sensor_tags(
            sensor_tag_ids=list(energy_cumulative_sensor_tag_ids),
            dates=[
                query.start + timedelta(days=i) for i in range((query.end - query.start).days + 1)
            ],
        )
        if df_raw.empty:
            result.append(AreaKwhTotalUsageDto(id=area.id, name=area.name, kwh=0))
            continue

        kwh_usage = 0
        for day in range((query.end - query.start).days + 1):
            df_min = consumption_data_processor.regularize_minutely_with_flags(
                df_raw=df_raw,
                day=query.start + timedelta(days=day),
                ts_col="timestamp",
                kwh_col="value",
                maximum_interpolation_gap_minutes=30,
                neighbor_padding_minutes=30,
                source_timezone="Asia/Taipei",
                strict_drop=True,
            )
            kwh_usage += df_min["kwh_usage"].sum()

        result.append(AreaKwhTotalUsageDto(id=area.id, name=area.name, kwh=kwh_usage))

    return result
