from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceCategory, DeviceTypeEnum, GenericUUID

from ..rules import (
    OnlyDeviceNodeCanChangeDeviceTypeRule,
    OnlyDeviceNodeCanHaveSensorTagsRule,
    OnlyGroupNodeCanHaveChildNodesRule,
)
from .creator import Creator


@dataclass(kw_only=True)
class Node(AggregateRoot):
    name: str = field(metadata={"description": "Node name"})
    device_type: DeviceCategory | None = field(metadata={"description": "Category of the device"})

    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    parent_id: GenericUUID | None = field(
        default=None, metadata={"description": "ID of the parent node"}
    )
    node_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of child node IDs"}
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

    @property
    def is_device_node(self) -> bool:
        return self.device_type is not None

    @property
    def is_group_node(self) -> bool:
        return self.device_type is None

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def change_device_type(self, device_type: DeviceTypeEnum) -> None:
        self.check_rule(OnlyDeviceNodeCanChangeDeviceTypeRule(is_device_node=self.is_device_node))
        self.device_type = DeviceTypeRegistry.get_by_type(device_type)

    def sync_nodes(self, node_ids: list[GenericUUID]) -> None:
        self.check_rule(OnlyGroupNodeCanHaveChildNodesRule(is_group_node=self.is_group_node))
        self.node_ids = node_ids

    def sync_sensor_tags(self, sensor_tag_ids: list[GenericUUID]) -> None:
        self.check_rule(OnlyDeviceNodeCanHaveSensorTagsRule(is_device_node=self.is_device_node))
        self.sensor_tag_ids = sensor_tag_ids

    @staticmethod
    def create_group_node(
        name: str,
        plant_id: GenericUUID,
        node_ids: list[GenericUUID],
    ) -> "Node":
        node = Node(name=name, device_type=None, plant_id=plant_id, node_ids=node_ids)
        return node

    @staticmethod
    def create_device_node(
        name: str,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum,
        sensor_tag_ids: list[GenericUUID],
    ) -> "Node":
        node = Node(
            name=name,
            device_type=DeviceTypeRegistry.get_by_type(device_type),
            plant_id=plant_id,
            sensor_tag_ids=sensor_tag_ids,
        )
        return node
