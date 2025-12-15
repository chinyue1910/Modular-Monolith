from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from typing import Any

from .value_objects import GenericUUID, DomainEventSourceDefaultDict


@dataclass(kw_only=True)
class DomainEvent:
    id: GenericUUID = field(
        default_factory=GenericUUID.next_id, metadata={"description": "事件 ID"}
    )


@dataclass(kw_only=True)
class DomainEventSource(DomainEvent):
    aggregate_id: GenericUUID = field(metadata={"description": "聚合根 ID"})
    aggregate_type: str = field(metadata={"description": "聚合根類型"})
    event_type: str = field(metadata={"description": "事件類型"})
    occurred_on: datetime = field(
        default_factory=datetime.now, metadata={"description": "事件發生時間"}
    )
    version: int = field(metadata={"description": "事件版本"})
    payload: dict[str, Any] = field(init=False, metadata={"description": "事件有效負載"})

    def __post_init__(self):
        self.payload = {
            k.name: getattr(self, k.name)
            for k in fields(self)
            if k.name not in [f.name for f in fields(DomainEventSourceDefaultDict)]
        }

    @property
    def default_dict(self) -> DomainEventSourceDefaultDict:
        return DomainEventSourceDefaultDict(
            id=self.id,
            aggregate_id=self.aggregate_id,
            aggregate_type=self.aggregate_type,
            event_type=self.event_type,
            occurred_on=self.occurred_on,
            version=self.version,
        )
