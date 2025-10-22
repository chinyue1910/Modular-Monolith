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
