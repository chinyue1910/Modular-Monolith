from dataclasses import dataclass, field, fields
from datetime import datetime, date, time
from typing import Any
from uuid import UUID

from .value_objects import DomainEventDefaultDict, GenericUUID


@dataclass(kw_only=True)
class DomainEvent:
    id: GenericUUID = field(
        default_factory=GenericUUID.next_id, metadata={"description": "事件 ID"}
    )
    correlation_id: GenericUUID | None = field(default=None, metadata={"description": "執行 ID"})
    aggregate_id: GenericUUID = field(metadata={"description": "聚合根 ID"})
    aggregate_type: str = field(metadata={"description": "聚合根類型"})
    event_type: str = field(metadata={"description": "事件類型"})
    occurred_on: datetime = field(
        default_factory=datetime.now, metadata={"description": "事件發生時間"}
    )
    version: int = field(default=0, metadata={"description": "事件版本"})
    trigger_by_id: GenericUUID | None = field(default=None, metadata={"description": "觸發者 ID"})
    payload: Any = field(init=False, metadata={"description": "事件有效負載"})
    eta: datetime | None = field(default=None, metadata={"description": "事件觸發時間"})

    def __post_init__(self):
        self.payload = {
            k.name: getattr(self, k.name).hex
            if isinstance(getattr(self, k.name), UUID)
            else getattr(self, k.name).strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(getattr(self, k.name), datetime)
            else getattr(self, k.name).strftime("%Y-%m-%d")
            if isinstance(getattr(self, k.name), date)
            else getattr(self, k.name).strftime("%H:%M:%S")
            if isinstance(getattr(self, k.name), time)
            else getattr(self, k.name)
            for k in fields(self)
            if k.name not in [f.name for f in fields(DomainEventDefaultDict)]
            and k.init is not False
        }

    @property
    def default_dict(self) -> DomainEventDefaultDict:
        return DomainEventDefaultDict(
            id=self.id,
            correlation_id=self.correlation_id,
            aggregate_id=self.aggregate_id,
            aggregate_type=self.aggregate_type,
            event_type=self.event_type,
            occurred_on=self.occurred_on,
            version=self.version,
            trigger_by_id=self.trigger_by_id,
        )
