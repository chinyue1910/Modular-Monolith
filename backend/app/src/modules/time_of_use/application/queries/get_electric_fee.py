from dataclasses import dataclass, field
from datetime import date

from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.queries import Query

from ...domain.repositories import TimeOfUseRepository
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID


@dataclass
class GetElectricFee(Query):
    date: "date" = field(metadata={"description": "日期，格式YYYY-MM-DD"})
    tariff_id: GenericUUID = field(metadata={"description": "電價方案ID"})
    powermeter_ids: list[GenericUUID] = field(metadata={"description": "電表ID列表"})


@time_of_use_module.add(GetElectricFee)
async def get_electric_fee(query: GetElectricFee, time_of_use_repository: TimeOfUseRepository):
    time_of_use = await time_of_use_repository.get_by_tariff_id(query.tariff_id)
    if not time_of_use:
        raise ApplicationException(f"Tariff with ID {query.tariff_id} not found.")

    tariff = next(tariff for tariff in time_of_use.tariffs if tariff.id == query.tariff_id)
    
    