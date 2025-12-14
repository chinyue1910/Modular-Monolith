from dataclasses import dataclass, field
from datetime import date
from typing import Any

from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.commands import Command

from ...domain.entities import TimeOfUse
from ...domain.repositories import TimeOfUseRepository


@dataclass
class CreateTimeOfUseCommand(Command):
    version: str = field(metadata={"description": "版本號"})
    currency: str = field(metadata={"description": "貨幣單位"})
    start_date: date = field(metadata={"description": "開始日期"})
    summer_start: date = field(metadata={"description": "夏季開始日期"})
    summer_end: date = field(metadata={"description": "夏季結束日期"})
    config: dict[str, Any] = field(metadata={"description": "時間電價配置"})

    def __post_init__(self):
        if self.summer_start > self.summer_end:
            raise ValueError("夏季開始日期不能晚於夏季結束日期")


@time_of_use_module.add_command_handler(CreateTimeOfUseCommand)
async def create_time_of_use(
    command: CreateTimeOfUseCommand, time_of_use_repository: TimeOfUseRepository
):
    time_of_use = TimeOfUse.create(
        version=command.version,
        currency=command.currency,
        start_date=command.start_date,
        summer_start=command.summer_start,
        summer_end=command.summer_end,
        config=command.config,
    )
    await time_of_use_repository.add(time_of_use)
