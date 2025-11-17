from dataclasses import dataclass, field

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class PlantCreatedEvent(DomainEvent):
    plant_id: GenericUUID = field(metadata={"description": "The ID of the created plant"})
    created_by_id: GenericUUID = field(
        metadata={"description": "The ID of the user who created the plant"}
    )


@dataclass(kw_only=True)
class PlantDeletedEvent(DomainEvent):
    plant_id: GenericUUID = field(metadata={"description": "The ID of the deleted plant"})
