from dataclasses import dataclass, field
from datetime import date

from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.queries import Query

from ...domain.repositories import TimeOfUseRepository
from ..dtos import TariffDto


@dataclass
class GetTariffsQuery(Query[list[TariffDto]]):
    date: "date" = field(metadata={"description": "日期"})


@time_of_use_module.add_query_handler(GetTariffsQuery)
async def get_tariffs(
    query: GetTariffsQuery, time_of_use_repository: TimeOfUseRepository
) -> list[TariffDto]:
    time_of_use = await time_of_use_repository.get_by_start_date(query.date)
    return (
        [TariffDto(**tariff.to_dict(include={"id", "name"})) for tariff in time_of_use.tariffs]
        if time_of_use
        else []
    )
