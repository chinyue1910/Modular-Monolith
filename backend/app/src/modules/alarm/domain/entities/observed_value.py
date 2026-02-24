from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID
from .sensor_tag import SensorTag


@dataclass(kw_only=True)
class ObservedValue(Entity):
    sensor_tag: SensorTag = field(metadata={"description": "感測器標籤"})
    value: float | None = field(metadata={"description": "數值"})
    trigger: bool = field(metadata={"description": "是否為觸發條件之一"})

    @staticmethod
    def create(sensor_tag_id: GenericUUID, value: float | None, trigger: bool) -> "ObservedValue":
        return ObservedValue(
            sensor_tag=SensorTag.create(id=sensor_tag_id), value=value, trigger=trigger
        )
