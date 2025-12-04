from dataclasses import dataclass, field

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID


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
class WorkOrderMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該工單"

    work_order_id: GenericUUID = field(
        metadata={"description": "The ID of the work order to check"}
    )
    work_order_ids: list[GenericUUID] = field(
        metadata={"description": "List of work order IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.work_order_id not in self.work_order_ids
