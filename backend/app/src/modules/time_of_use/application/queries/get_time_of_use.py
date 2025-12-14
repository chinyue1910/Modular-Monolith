from dataclasses import dataclass, field
from datetime import date

from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.queries import Query
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import TimeOfUseRepository
from ..dtos import TimeOfUseDto


@dataclass
class GetTimeOfUseQuery(Query[TimeOfUseDto]):
    date: "date" = field(metadata={"description": "日期"})


@time_of_use_module.add_query_handler(GetTimeOfUseQuery)
async def get_time_of_use(
    query: GetTimeOfUseQuery, time_of_use_repository: TimeOfUseRepository
) -> TimeOfUseDto:
    time_of_use = await time_of_use_repository.get_by_start_date(query.date)
    if not time_of_use:
        raise ApplicationException(f"找不到日期 {query.date} 對應的時段方案")
    return TimeOfUseDto(**time_of_use.to_dict(exclude={"basic_fee", "tariffs"}))
