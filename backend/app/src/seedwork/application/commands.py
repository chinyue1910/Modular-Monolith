from dataclasses import dataclass, field, fields
from datetime import datetime
from typing import Any, ClassVar

from ..domain.value_objects import GenericUUID
from ..domain.utils import deserialize_value, serialize_value


@dataclass(kw_only=True)
class Command:
    _registry: ClassVar[dict[str, type["Command"]]] = {}

    id: GenericUUID = field(default_factory=GenericUUID.next_id)
    trigger_by_id: GenericUUID | None = field(default=None, metadata={"description": "觸發者 ID"})
    eta: datetime | None = field(default=None, metadata={"description": "事件觸發時間"})

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        cls._registry[cls.__name__] = cls

    def serialize(self) -> dict[str, Any]:
        return {
            field.name: serialize_value(getattr(self, field.name)) for field in fields(self)
        } | {"command_type": self.__class__.__name__}

    @classmethod
    def deserialize(cls, data: dict[str, Any]) -> "Command":
        command_class = cls._registry.get(data["command_type"], cls)

        return command_class(
            **{field.name: deserialize_value(data[field.name], field.type) for field in fields(cls)}
        )
