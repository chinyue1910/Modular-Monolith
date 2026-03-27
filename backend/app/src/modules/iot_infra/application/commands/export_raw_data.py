from collections.abc import Awaitable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Callable

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.events import ExportRawDataRequested
from ...domain.repositories import PlantRepository


@dataclass(kw_only=True)
class ExportRawDataCommand(Command):
    sensor_tag_ids: list[GenericUUID] = field(metadata={"description": "感測器ID"})
    start_date: date = field(metadata={"description": "開始日期"})
    end_date: date = field(metadata={"description": "結束日期"})
    start_at: datetime = field(init=False, metadata={"description": "開始時間"})
    end_at: datetime = field(init=False, metadata={"description": "結束時間"})

    def __post_init__(self):
        self.start_at = datetime.combine(self.start_date, datetime.min.time())
        self.end_at = datetime.combine(self.end_date, datetime.max.time())


@iot_infra_module.register_handler(ExportRawDataCommand)
async def export_raw_data(
    command: ExportRawDataCommand,
    plant_repository: PlantRepository,
    current_user: CurrentUser,
    publish_event: Callable[[DomainEvent], Awaitable[None]],
) -> None:
    plants = await plant_repository.get_by_user_id(current_user.id)
    if set(command.sensor_tag_ids) - {
        sensor_tag_id for plant in plants for sensor_tag_id in plant.sensor_tag_ids
    }:
        raise ApplicationException("指定的感測器ID不存在", 400)

    await publish_event(
        ExportRawDataRequested(
            aggregate_id=command.id,
            aggregate_type=command.__class__.__name__,
            event_type=ExportRawDataRequested.__name__,
            access_token=current_user.access_token,
            name=f"感測器原始資料{command.start_date}-{command.end_date}.xlsx",
            sensor_tag_ids=command.sensor_tag_ids,
            start_at=command.start_at,
            end_at=command.end_at,
        )
    )
