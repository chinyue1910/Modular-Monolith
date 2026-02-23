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


@time_of_use_module.register_handler(GetTimeOfUseQuery)
async def get_time_of_use(
    query: GetTimeOfUseQuery, time_of_use_repository: TimeOfUseRepository
) -> TimeOfUseDto:
    time_of_use = await time_of_use_repository.get_by_start_date(query.date)
    if not time_of_use:
        raise ApplicationException(f"找不到日期 {query.date} 對應的時段方案")
    return TimeOfUseDto(
        id=time_of_use.id,
        version=time_of_use.version,
        currency=time_of_use.currency,
        start_date=time_of_use.start_date,
        summer_start=time_of_use.summer_start,
        summer_end=time_of_use.summer_end,
    )
