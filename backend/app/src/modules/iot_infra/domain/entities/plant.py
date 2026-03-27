from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..events import PlantCreatedEvent
from ..value_objects import Address, Geolocation
from .creator import Creator


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    plant_uid: str = field(metadata={"description": "Unique identifier for the plant"})
    name: str = field(metadata={"description": "Name of the plant"})
    address: Address = field(
        default_factory=Address, metadata={"description": "Address of the plant"}
    )
    location: Geolocation = field(
        default_factory=Geolocation, metadata={"description": "Geolocation of the plant"}
    )
    node_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of node IDs"}
    )
    device_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of device IDs"}
    )
    gateway_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of gateway IDs"}
    )
    sensor_tag_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of sensor_tag IDs"}
    )
    creator: Creator | None = field(
        default=None, repr=False, metadata={"description": "Creator information"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def update_address(
        self,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        address: str | None = None,
    ) -> None:
        self.address = Address(
            country=country,
            state=state,
            city=city,
            address=address,
        )

    def update_location(
        self, longitude: float | None = None, latitude: float | None = None
    ) -> None:
        self.location = Geolocation(longitude=longitude, latitude=latitude)

    @staticmethod
    def create(plant_uid: str, name: str) -> "Plant":
        plant = Plant(plant_uid=plant_uid, name=name)
        plant.register_event(
            PlantCreatedEvent(
                aggregate_id=plant.id,
                aggregate_type=plant.__class__.__name__,
                event_type=PlantCreatedEvent.__name__,
            )
        )
        return plant
