from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from src.modules.ems.application import ems_module
from src.seedwork.application.commands import Command

from ...domain.entities import TimeOfUse
from ...domain.repositories import TimeOfUseRepository


@dataclass
class CreateTimeOfUseCommand(Command):
    version: str = field(metadata={"description": "版本號"})
    currency: str = field(metadata={"description": "貨幣單位"})
    start_date: date = field(metadata={"description": "開始日期"})
    summer_start: str = field(metadata={"description": "夏季開始日期(%m-%d)"})
    summer_end: str = field(metadata={"description": "夏季結束日期(%m-%d)"})
    summer_start_date: date = field(init=False)
    summer_end_date: date = field(init=False)
    tariffs: list[dict[str, Any]] = field(metadata={"description": "時間電價配置"})

    def __post_init__(self):
        self.summer_start_date = datetime.strptime(
            f"{self.start_date.year}-{self.summer_start}", "%Y-%m-%d"
        ).date()
        self.summer_end_date = datetime.strptime(
            f"{self.start_date.year}-{self.summer_end}", "%Y-%m-%d"
        ).date()

        if self.summer_start_date > self.summer_end_date:
            raise ValueError("夏季開始日期不能晚於夏季結束日期")

        if len({tariff["name"] for tariff in self.tariffs}) != len(self.tariffs):
            raise ValueError("每個電價的名稱都必須唯一")


@ems_module.register_handler(CreateTimeOfUseCommand)
async def create_time_of_use(
    command: CreateTimeOfUseCommand, time_of_use_repository: TimeOfUseRepository
):
    time_of_use = TimeOfUse.create(
        version=command.version,
        currency=command.currency,
        start_date=command.start_date,
        summer_start=command.summer_start,
        summer_end=command.summer_end,
        tariffs=command.tariffs,
    )
    await time_of_use_repository.add(time_of_use)
