from dataclasses import dataclass

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class UserMustBeDescendantOfCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該使用者資訊"

    user_id: GenericUUID
    descendants_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.user_id not in self.descendants_ids


@dataclass(kw_only=True)
class PlantMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該案場"

    plant_id: GenericUUID
    plant_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.plant_id not in self.plant_ids


@dataclass(kw_only=True)
class GatewayMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Gateway"

    gateway_id: GenericUUID
    gateway_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.gateway_id not in self.gateway_ids


@dataclass(kw_only=True)
class TagMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Tag"

    tag_id: GenericUUID
    tag_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.tag_id not in self.tag_ids


@dataclass(kw_only=True)
class ScadaMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Scada"

    scada_id: GenericUUID
    scada_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.scada_id not in self.scada_ids


@dataclass(kw_only=True)
class NodeMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該Node"

    node_id: GenericUUID
    node_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.node_id not in self.node_ids
