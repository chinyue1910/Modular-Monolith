from dataclasses import dataclass, field

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID
from .value_objects import WorkOrderStatus, MaintainRuleStatus
from typing import TYPE_CHECKING, override

if TYPE_CHECKING:
    from .entities import MaintainRule, WorkOrder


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


@dataclass(kw_only=True)
class DeviceMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該設備"

    device_id: GenericUUID = field(metadata={"description": "The ID of the device to check"})
    device_ids: list[GenericUUID] = field(
        metadata={"description": "List of device IDs accessible by the current user"}
    )

    @override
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

    @override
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

    @override
    def is_broken(self) -> bool:
        return self.work_order_id not in self.work_order_ids


@dataclass(kw_only=True)
class OnlyPendingWorkOrderCanBeModifiedRule(BusinessRule):
    _message: str = "僅有等待執行的工單能被修改"

    work_order: WorkOrder = field(metadata={"description": "The status of the work order to check"})

    @override
    def is_broken(self) -> bool:
        return self.work_order.status != WorkOrderStatus.pending


@dataclass(kw_only=True)
class OnlyDispatchedWorkOrderCanBeUploadedImageRule(BusinessRule):
    _message: str = "僅有已派遣的工單能上傳圖片"

    work_order: WorkOrder = field(metadata={"description": "The status of the work order to check"})

    @override
    def is_broken(self) -> bool:
        return self.work_order.status == WorkOrderStatus.scheduled


@dataclass(kw_only=True)
class OnlyPendingWorkOrderCanBeStartedRule(BusinessRule):
    _message: str = "僅有等待執行的工單能被開始"

    work_order: WorkOrder = field(metadata={"description": "The status of the work order to check"})

    @override
    def is_broken(self) -> bool:
        return self.work_order.status != WorkOrderStatus.pending


@dataclass(kw_only=True)
class WorkOrderMustHaveAssigneeAndExpectCompletedTimeBeforeStartRule(BusinessRule):
    _message: str = "預計完成時間以及受派人必須在工單開始進行前設定"

    work_order: WorkOrder = field(metadata={"description": "The status of the work order to check"})

    @override
    def is_broken(self) -> bool:
        return (
            self.work_order.assignee is None
            or self.work_order.process_life_cycle.expect_completed_at is None
        )


@dataclass(kw_only=True)
class OnlyInProgresWorkOrderCanBeCompletedRule(BusinessRule):
    _message: str = "僅有進行中狀態的工單能被完成"

    work_order: WorkOrder = field(metadata={"description": "The status of the work order to check"})

    @override
    def is_broken(self) -> bool:
        return self.work_order.status != WorkOrderStatus.in_progress


@dataclass(kw_only=True)
class OnlyPendingAndInProgresWorkOrderCanBeCancelledRule(BusinessRule):
    _message: str = "僅有等待執行或進行中的工單能被取消"

    work_order: WorkOrder = field(metadata={"description": "The status of the work order to check"})

    @override
    def is_broken(self) -> bool:
        return self.work_order.status not in [WorkOrderStatus.pending, WorkOrderStatus.in_progress]


@dataclass(kw_only=True)
class MaintainRuleCanOnlyBeRevokedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能撤銷自己建立的維護規則"

    maintain_rule: "MaintainRule" = field(metadata={"description": "The maintain rule to check"})
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintain_rule.creator is None
            or self.maintain_rule.creator.id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyUnderReviewMaintainRuleCanBeRevokedRule(BusinessRule):
    _message: str = "僅有審核中狀態的維護規則能被撤銷"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintain_rule.status != MaintainRuleStatus.under_review


@dataclass(kw_only=True)
class MaintainRuleCanOnlyBeResubmittedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能重新送出自己建立的維護規則"

    maintain_rule: "MaintainRule" = field(metadata={"description": "The maintain rule to check"})
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintain_rule.creator is None
            or self.maintain_rule.creator.id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyDraftMaintainRuleCanBeResubmittedRule(BusinessRule):
    _message: str = "維護規則非草稿狀態不能被重新送出"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintain_rule.status != MaintainRuleStatus.draft


@dataclass(kw_only=True)
class OverdueMaintainRuleCannotBeResubmittedRule(BusinessRule):
    _message: str = "逾期的維護規則不能被重新送出"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintain_rule.is_overdue


@dataclass(kw_only=True)
class MaintainRuleCanOnlyBeUpdatedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能更新自己建立的維護規則"

    maintain_rule: "MaintainRule" = field(metadata={"description": "The maintain rule to check"})
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintain_rule.creator is None
            or self.maintain_rule.creator.id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyDraftOrRejectedMaintainRuleCanBeUpdatedRule(BusinessRule):
    _message: str = "僅有草稿或拒絕狀態的維護規則能被更新"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return (
            self.maintain_rule.status != MaintainRuleStatus.draft
            and self.maintain_rule.status != MaintainRuleStatus.rejected
        )


@dataclass(kw_only=True)
class MaintainRuleCanOnlyBeDeletedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能刪除自己建立的維護規則"

    maintain_rule: "MaintainRule" = field(metadata={"description": "The maintain rule to check"})
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintain_rule.creator is None
            or self.maintain_rule.creator.id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyDraftMaintainRuleCanBeDeletedRule(BusinessRule):
    _message: str = "僅有草稿狀態的維護規則能被刪除"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the maintain rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintain_rule.status != MaintainRuleStatus.draft


@dataclass(kw_only=True)
class OnlyUnderReviewMaintainRuleCanBeApprovedRule(BusinessRule):
    _message: str = "僅有審核中狀態的維護規則能被批準"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the maintain rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintain_rule.status != MaintainRuleStatus.under_review


@dataclass(kw_only=True)
class OnlyUnderReviewMaintainRuleCanBeRejectedRule(BusinessRule):
    _message: str = "僅有審核中狀態的維護規則能被拒絕"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the maintain rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintain_rule.status != MaintainRuleStatus.under_review


@dataclass(kw_only=True)
class OnlyRejectedMaintainRuleCanAddRejectMessageRule(BusinessRule):
    _message: str = "僅有拒絕狀態的維護規則能被添加拒絕原因"

    maintain_rule: MaintainRule = field(
        metadata={"description": "The status of the maintain rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintain_rule.status != MaintainRuleStatus.rejected
