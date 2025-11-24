from dataclasses import dataclass, field

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class UserMustBeDescendantOfCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該使用者資訊"

    user_id: GenericUUID = field(metadata={"description": "The ID of the user to check"})
    descendants_ids: list[GenericUUID] = field(
        metadata={"description": "List of descendant user IDs of the current user"}
    )

    def is_broken(self) -> bool:
        return self.user_id not in self.descendants_ids


@dataclass(kw_only=True)
class PlantMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該案場"

    plant_id: GenericUUID = field(metadata={"description": "The ID of the plant to check"})
    plant_ids: list[GenericUUID] = field(
        metadata={"description": "List of plant IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.plant_id not in self.plant_ids


@dataclass(kw_only=True)
class GatewayMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Gateway"

    gateway_id: GenericUUID = field(metadata={"description": "The ID of the gateway to check"})
    gateway_ids: list[GenericUUID] = field(
        metadata={"description": "List of gateway IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.gateway_id not in self.gateway_ids


@dataclass(kw_only=True)
class SensorTagMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該SensorTag"

    sensor_tag_id: GenericUUID = field(
        metadata={"description": "The ID of the sensor_tag to check"}
    )
    sensor_tag_ids: list[GenericUUID] = field(
        metadata={"description": "List of sensor_tag IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.sensor_tag_id not in self.sensor_tag_ids


@dataclass(kw_only=True)
class ScadaMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Scada"

    scada_id: GenericUUID = field(metadata={"description": "The ID of the SCADA to check"})
    scada_ids: list[GenericUUID] = field(
        metadata={"description": "List of SCADA IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.scada_id not in self.scada_ids


@dataclass(kw_only=True)
class NodeMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Node"

    node_id: GenericUUID = field(metadata={"description": "The ID of the node to check"})
    node_ids: list[GenericUUID] = field(
        metadata={"description": "List of node IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.node_id not in self.node_ids


@dataclass(kw_only=True)
class DeviceMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Device"

    device_id: GenericUUID = field(metadata={"description": "The ID of the device to check"})
    device_ids: list[GenericUUID] = field(
        metadata={"description": "List of device IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.device_id not in self.device_ids
