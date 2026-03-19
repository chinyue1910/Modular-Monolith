from dataclasses import dataclass
from datetime import datetime

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class ExportRawDataRequestAccepted(DomainEvent):
    access_token: str
    name: str
    sensor_tag_ids: list[GenericUUID]
    start_datetime: datetime
    end_datetime: datetime
