from dataclasses import dataclass, field, asdict
from .value_objects import GenericUUID
from datetime import datetime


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
    payload: dict = field(init=False, metadata={"description": "事件有效負載"})

    def __post_init__(self):
        self.payload = {
            k: v
            for k, v in asdict(self).items()
            if k
            not in {
                "id",
                "aggregate_id",
                "aggregate_type",
                "event_type",
                "version",
            }
        }

    @property
    def default_dict(self) -> dict:
        return {
            "id": self.id,
            "aggregate_id": self.aggregate_id,
            "aggregate_type": self.aggregate_type,
            "event_type": self.event_type,
            "occurred_on": self.occurred_on,
            "version": self.version,
        }
