from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class Device(Entity):
    name: str | None = field(default=None, metadata={"description": "設備名稱"})
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "案場 ID"})
    plant_name: str | None = field(default=None, metadata={"description": "案場名稱"})
