from dataclasses import dataclass, field
from typing import override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class PlantMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該案場"

    plant_id: GenericUUID = field(metadata={"description": "The ID of the plant to check"})
    plant_ids: list[GenericUUID] = field(
        metadata={"description": "List of plant IDs accessible by the current user"}
    )

    @override
    def is_broken(self) -> bool:
        return self.plant_id not in self.plant_ids
