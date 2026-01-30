from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceCategory, DeviceTypeEnum, GenericUUID

from .creator import Creator


@dataclass(kw_only=True)
class Device(AggregateRoot):
    name: str = field(metadata={"description": "Node name"})
    device_type: DeviceCategory = field(metadata={"description": "Category of the device"})

    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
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

    def change_device_type(self, device_type: DeviceTypeEnum) -> None:
        self.device_type = DeviceTypeRegistry.get_by_type(device_type)

    def sync_sensor_tags(self, sensor_tag_ids: list[GenericUUID]) -> None:
        self.sensor_tag_ids = sensor_tag_ids

    @staticmethod
    def create(
        name: str,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum,
        sensor_tag_ids: list[GenericUUID],
    ) -> "Device":
        device = Device(
            name=name,
            device_type=DeviceTypeRegistry.get_by_type(device_type),
            plant_id=plant_id,
            sensor_tag_ids=sensor_tag_ids,
        )
        return device
