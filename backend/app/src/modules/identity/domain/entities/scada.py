from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class Scada(Entity):
    name: str | None = field(default=None, metadata={"description": "Name of the SCADA system"})
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "Associated plant ID"}
    )
