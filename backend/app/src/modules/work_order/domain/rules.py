from dataclasses import dataclass, field

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID
from datetime import datetime
from .value_objects import WorkOrderStatus, MaintainRuleStatus
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .entities import MaintainRule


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
class UndispatchedWorkOrderCannotBeModifiedRule(BusinessRule):
    _message: str = "未派工的工單不能被修改"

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
class OnlyInProgresWorkOrderCanBeCompletedRule(BusinessRule):
    _message: str = "僅有進行中狀態的工單能被完成"

    status: WorkOrderStatus = field(
        metadata={"description": "The status of the work order to check"}
    )

    def is_broken(self) -> bool:
        return self.status != WorkOrderStatus.in_progress


@dataclass(kw_only=True)
class OnlyInProgresWorkOrderCanBeCancelledRule(BusinessRule):
    _message: str = "僅有進行中狀態的工單能被取消"

    status: WorkOrderStatus = field(
        metadata={"description": "The status of the work order to check"}
    )

    def is_broken(self) -> bool:
        return self.status != WorkOrderStatus.in_progress


@dataclass(kw_only=True)
class MaintainRuleCanOnlyBeRevokedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能撤銷自己建立的維護規則"

    maintain_rule: "MaintainRule" = field(metadata={"description": "The maintain rule to check"})
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    def is_broken(self) -> bool:
        return (
            self.maintain_rule.creator is None
            or self.maintain_rule.creator.id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyUnderReviewMaintainRuleCanBeRevokedRule(BusinessRule):
    _message: str = "僅有審核中狀態的維護規則能被撤銷"

    status: MaintainRuleStatus = field(
        metadata={"description": "The status of the work order to check"}
    )

    def is_broken(self) -> bool:
        return self.status != MaintainRuleStatus.under_review


@dataclass(kw_only=True)
class MaintainRuleCanOnlyBeResubmittedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能重新送出自己建立的維護規則"

    maintain_rule: "MaintainRule" = field(metadata={"description": "The maintain rule to check"})
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    def is_broken(self) -> bool:
        return (
            self.maintain_rule.creator is None
            or self.maintain_rule.creator.id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyDraftMaintainRuleCanBeResubmittedRule(BusinessRule):
    _message: str = "維護規則非草稿狀態不能被重新送出"

    status: MaintainRuleStatus = field(
        metadata={"description": "The status of the work order to check"}
    )

    def is_broken(self) -> bool:
        return self.status != MaintainRuleStatus.draft


@dataclass(kw_only=True)
class OverdueMaintainRuleCannotBeResubmittedRule(BusinessRule):
    _message: str = "逾期的維護規則不能被重新送出"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the work order to check"}
    )

    def is_broken(self) -> bool:
        return self.maintain_rule.is_overdue
