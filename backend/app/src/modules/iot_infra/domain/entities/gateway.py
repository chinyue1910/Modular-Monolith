from dataclasses import dataclass, field
from datetime import datetime, timedelta

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class Gateway(AggregateRoot):
    name: str = field(metadata={"description": "Gateway name"})
    vendor: str = field(metadata={"description": "Vendor of the gateway"})
    description: str | None = field(
        default=None, metadata={"description": "Description of the gateway"}
    )
    client_id: str = field(metadata={"description": "Client ID of the gateway"})
    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    sensor_tag_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of sensor_tag IDs"}
    )
    connection_status_updated_at: datetime | None = field(
        default=None, metadata={"description": "Connect status of the gateway"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

    @property
    def connection_status(self) -> bool:
        if self.connection_status_updated_at is None:
            return False
        return datetime.now() - self.connection_status_updated_at < timedelta(minutes=5)

    def update_description(self, description: str | None = None) -> None:
        self.description = description

    @staticmethod
    def create(name: str, vendor: str, client_id: str, plant_id: GenericUUID) -> "Gateway":
        gateway = Gateway(name=name, vendor=vendor, client_id=client_id, plant_id=plant_id)
        return gateway
