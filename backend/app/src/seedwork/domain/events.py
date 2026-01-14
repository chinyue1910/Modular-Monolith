from dataclasses import dataclass, field, fields
from datetime import datetime
from typing import Any, ClassVar

from .value_objects import GenericUUID
from .utils import serialize_value, deserialize_value


@dataclass(kw_only=True)
class DomainEvent:
    _registry: ClassVar[dict[str, type["DomainEvent"]]] = {}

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
    eta: datetime | None = field(default=None, metadata={"description": "事件觸發時間"})

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        cls._registry[cls.__name__] = cls

    def serialize(self) -> dict[str, Any]:
        return {field.name: serialize_value(getattr(self, field.name)) for field in fields(self)}

    @classmethod
    def deserialize(cls, data: dict[str, Any]) -> "DomainEvent":
        event_class = cls._registry.get(data["event_type"], cls)

        return event_class(
            **{
                field.name: deserialize_value(data[field.name], field.type)
                for field in fields(event_class)
            }
        )

    @property
    def payload(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for instant_field in fields(self):
            if instant_field.name in (
                "id",
                "correlation_id",
                "aggregate_id",
                "aggregate_type",
                "event_type",
                "occurred_on",
                "version",
                "trigger_by_id",
            ):
                continue

            result[instant_field.name] = serialize_value(getattr(self, instant_field.name))

        return result
