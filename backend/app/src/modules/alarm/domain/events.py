from dataclasses import dataclass

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class AlertRecordAcknowledgedEvent(DomainEvent):
    trigger_sensor_tag_ids: list[GenericUUID]
    code: str
    message: str
    create_work_order: bool
