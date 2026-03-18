from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceCategory, DeviceTypeEnum, GenericUUID

from ..rules import DeviceTypeMustHaveRequiredSensorTags
from .creator import Creator


@dataclass(kw_only=True)
class Device(AggregateRoot):
    name: str = field(metadata={"description": "設備名稱"})
    device_category: DeviceCategory = field(metadata={"description": "設備類別"})

    plant_id: GenericUUID = field(metadata={"description": "所屬案場ID"})
    sensor_tag_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "感測器標籤ID列表"}
    )
    creator: Creator | None = field(default=None, repr=False, metadata={"description": "建立者"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳"}
    )

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def change_device_type(
        self, device_type: DeviceTypeEnum, sensor_tag_metadata: dict[GenericUUID, str]
    ) -> None:
        device_category = DeviceTypeRegistry.get_by_type(device_type)
        self.check_rule(
            DeviceTypeMustHaveRequiredSensorTags(
                device_category=device_category, sensor_tag_metadata=sensor_tag_metadata
            )
        )
        self.device_category = device_category
        self.sensor_tag_ids = list(sensor_tag_metadata.keys())

    @staticmethod
    def create(
        name: str,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum,
        sensor_tag_metadata: dict[GenericUUID, str],
    ) -> "Device":
        device = Device(
            name=name,
            device_category=DeviceTypeRegistry.get_by_type(device_type),
            plant_id=plant_id,
            sensor_tag_ids=list(sensor_tag_metadata.keys()),
        )
        device.check_rule(
            DeviceTypeMustHaveRequiredSensorTags(
                device_category=device.device_category, sensor_tag_metadata=sensor_tag_metadata
            )
        )
        return device
