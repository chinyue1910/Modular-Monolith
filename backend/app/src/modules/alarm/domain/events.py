from dataclasses import dataclass

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class IncidentWorkOrderRequestedEvent(DomainEvent):
    device_id: GenericUUID
    code: str
    message: str
