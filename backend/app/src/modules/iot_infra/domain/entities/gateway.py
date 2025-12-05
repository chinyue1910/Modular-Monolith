from dataclasses import dataclass, field
from ipaddress import IPv4Address

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class Gateway(AggregateRoot):
    name: str = field(metadata={"description": "Gateway name"})
    vendor: str | None = field(default=None, metadata={"description": "Vendor of the gateway"})
    description: str | None = field(
        default=None, metadata={"description": "Description of the gateway"}
    )
    client_id: str = field(metadata={"description": "Client ID of the gateway"})
    ip: IPv4Address = field(metadata={"description": "IP address of the gateway"})
    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    sensor_tag_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of sensor_tag IDs"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def update_vendor(self, vendor: str | None = None) -> None:
        self.vendor = vendor

    def update_description(self, description: str | None = None) -> None:
        self.description = description

    def update_ip(self, ip: IPv4Address) -> None:
        self.ip = ip

    @staticmethod
    def create(
        name: str,
        plant_id: GenericUUID,
        client_id: str,
        ip: IPv4Address,
    ) -> "Gateway":
        gateway = Gateway(name=name, client_id=client_id, ip=ip, plant_id=plant_id)
        return gateway
