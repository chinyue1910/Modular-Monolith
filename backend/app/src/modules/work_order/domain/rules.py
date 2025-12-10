from dataclasses import dataclass, field

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID
from datetime import datetime
from .value_objects import WorkOrderStatus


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
class DeviceMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該設備"

    device_id: GenericUUID = field(metadata={"description": "The ID of the device to check"})
    device_ids: list[GenericUUID] = field(
        metadata={"description": "List of device IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.device_id not in self.device_ids


@dataclass(kw_only=True)
class MaintainRuleMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該維護規則"

    maintain_rule_id: GenericUUID = field(
        metadata={"description": "The ID of the maintain rule to check"}
    )
    maintain_rule_ids: list[GenericUUID] = field(
        metadata={"description": "List of maintain rule IDs accessible by the current user"}
    )

    def is_broken(self) -> bool:
        return self.maintain_rule_id not in self.maintain_rule_ids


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


@dataclass(kw_only=True)
class MaintainRuleMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該維護規則"
    
    maintain_rule_id: GenericUUID = field(
        metadata={"description": "The ID of the maintain rule to check"}
    )
    maintain_rule_ids: list[GenericUUID] = field(
        metadata={"description": "List of maintain rule IDs accessible by the current user"}
    )
    
    def is_broken(self) -> bool:
        return self.maintain_rule_id not in self.maintain_rule_ids



@dataclass(kw_only=True)
class WorkOrderCannotBeModifiedIfNotDispatchedRule(BusinessRule):
    _message: str = "工單未派工前不能被修改"

    dispatched_time: datetime = field(
        metadata={"description": "The dispatch time of the work order"}
    )
    status: WorkOrderStatus = field(
        metadata={"description": "The status of the work order to check"}
    )

    def is_broken(self) -> bool:
        return self.dispatched_time > datetime.now() or self.status != WorkOrderStatus.pending


@dataclass(kw_only=True)
class WorkOrderMustHaveAssigneeAndExpectCompletedTimeBeforeStartRule(BusinessRule):
    _message: str = "預計完成時間以及受派人必須在工單開始進行前設定"

    assignee: str | None = field(metadata={"description": "The assignee of the work order"})
    expect_completed_time: datetime | None = field(
        metadata={"description": "The expected completed time of the work order"}
    )

    def is_broken(self) -> bool:
        return self.assignee is None or self.expect_completed_time is None


@dataclass(kw_only=True)
class WorkOrderCannotBeCompletedIfStatusIsNotInProgressRule(BusinessRule):
    _message: str = "工單非進行中狀態不能被完成"

    status: WorkOrderStatus = field(
        metadata={"description": "The status of the work order to check"}
    )

    def is_broken(self) -> bool:
        return self.status != WorkOrderStatus.in_progress

@dataclass(kw_only=True)
class WorkOrderCannotBeCancelledIfStatusIsNotInProgressRule(BusinessRule)
    _message: str = "工單非進行中狀態不能被取消"
    
    status: WorkOrderStatus = field(
        metadata={"description": "The status of the work order to check"}
    )
    
    def is_broken(self) -> bool:
        return self.status != WorkOrderStatus.in_progress