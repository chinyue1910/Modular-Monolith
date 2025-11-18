from dataclasses import dataclass, field
from datetime import date

from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.queries import Query

from ...domain.repositories import TimeOfUseRepository
from ..dtos import TariffDto


@dataclass
class GetTariffsQuery(Query[list[TariffDto]]):
    start_date: date = field(metadata={"description": "開始日期，格式YYYY-MM-DD"})


@time_of_use_module.add(GetTariffsQuery)
async def get_tariffs(
    query: GetTariffsQuery, time_of_use_repository: TimeOfUseRepository
) -> list[TariffDto]:
    time_of_use = await time_of_use_repository.get_by_start_date(query.start_date)
    return [TariffDto(**tariff.to_dict()) for tariff in time_of_use.tariffs] if time_of_use else []
