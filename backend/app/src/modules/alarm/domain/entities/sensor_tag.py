from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class SensorTag(Entity):
    name: str | None = field(default=None, metadata={"description": "感測器名稱"})
    device_id: GenericUUID | None = field(default=None, metadata={"description": "設備 ID"})
    device_name: str | None = field(default=None, metadata={"description": "設備名稱"})
    data_type: str | None = field(default=None, metadata={"description": "資料類型"})
    topic: str | None = field(default=None, metadata={"description": "感測器 topic"})

    @staticmethod
    def create(id: GenericUUID) -> "SensorTag":
        return SensorTag(id=id)
