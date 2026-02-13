from dataclasses import dataclass, field
from typing import override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import DeviceCategory, GenericUUID


@dataclass(kw_only=True)
class DeviceTypeMustHaveRequiredSensorTags(BusinessRule):
    _message: str = "設備的種類必須包含所有必要的感測標籤"

    device_category: DeviceCategory = field(
        metadata={"description": "The device category to check"}
    )
    sensor_tag_metadata: dict[GenericUUID, str] = field(
        metadata={"description": "The sensor tag metadata to check"}
    )

    @override
    def is_broken(self) -> bool:
        return bool(
            set(self.device_category.required_attributes.keys())
            - set(self.sensor_tag_metadata.values())
        )
