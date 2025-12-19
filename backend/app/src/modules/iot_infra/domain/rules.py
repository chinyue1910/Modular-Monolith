from dataclasses import dataclass, field
from typing import override

from src.seedwork.domain.rules import BusinessRule


@dataclass(kw_only=True)
class OnlyGroupNodeCanHaveChildNodesRule(BusinessRule):
    _message: str = "只有群組節點才能擁有子節點"

    is_group_node: bool = field(
        metadata={"description": "Indicates whether the node is a group node"}
    )

    @override
    def is_broken(self) -> bool:
        return not self.is_group_node


@dataclass(kw_only=True)
class OnlyDeviceNodeCanHaveSensorTagsRule(BusinessRule):
    _message: str = "只有裝置節點才能擁有SensorTag"

    is_device_node: bool = field(
        metadata={"description": "Indicates whether the node is a device node"}
    )

    @override
    def is_broken(self) -> bool:
        return not self.is_device_node


@dataclass(kw_only=True)
class OnlyDeviceNodeCanChangeDeviceTypeRule(BusinessRule):
    _message: str = "只有裝置節點才能改變裝置類型"

    is_device_node: bool = field(
        metadata={"description": "Indicates whether the node is a device node"}
    )

    @override
    def is_broken(self) -> bool:
        return not self.is_device_node
