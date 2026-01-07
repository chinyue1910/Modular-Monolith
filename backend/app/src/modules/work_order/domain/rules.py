from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import MaintenanceRuleStatus, NotificationConfig, WorkOrderStatus, WorkOrderType

if TYPE_CHECKING:
    from .entities import MaintenanceRule, WorkOrder


@dataclass(kw_only=True)
class OnlyPendingWorkOrderCanBeModifiedRule(BusinessRule):
    _message: str = "僅有等待執行的工單能被修改"

    work_order: "WorkOrder" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.work_order.status != WorkOrderStatus.pending


@dataclass(kw_only=True)
class OnlyPendingWorkOrderCanBeStartedRule(BusinessRule):
    _message: str = "僅有等待執行的工單能被開始"

    work_order: "WorkOrder" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.work_order.status != WorkOrderStatus.pending


@dataclass(kw_only=True)
class WorkOrderMustHaveAssigneeAndExpectCompletedTimeBeforeStartRule(BusinessRule):
    _message: str = "預計完成時間以及受派人必須在工單開始進行前設定"

    work_order: "WorkOrder" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return (
            self.work_order.assignee is None
            or self.work_order.process_life_cycle.expect_completed_at is None
        )


@dataclass(kw_only=True)
class OnlyInProgresWorkOrderCanBeCompletedRule(BusinessRule):
    _message: str = "僅有進行中狀態的工單能被完成"

    work_order: "WorkOrder" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.work_order.status != WorkOrderStatus.in_progress


@dataclass(kw_only=True)
class OnlyPendingAndInProgresWorkOrderCanBeCancelledRule(BusinessRule):
    _message: str = "僅有等待執行或進行中的工單能被取消"

    work_order: "WorkOrder" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.work_order.status not in [WorkOrderStatus.pending, WorkOrderStatus.in_progress]


@dataclass(kw_only=True)
class OnlyIncidentWorkOrderCanBeDeletedRule(BusinessRule):
    _message: str = "僅有事件工單能被刪除"

    work_order: "WorkOrder" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.work_order.type != WorkOrderType.incident


@dataclass(kw_only=True)
class MaintenanceRuleCanOnlyBeRevokedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能撤銷自己建立的維護規則"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The maintenance rule to check"}
    )
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintenance_rule.created_event is None
            or self.maintenance_rule.created_event.trigger_by_id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyUnderReviewMaintenanceRuleCanBeRevokedRule(BusinessRule):
    _message: str = "僅有審核中狀態的維護規則能被撤銷"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.status != MaintenanceRuleStatus.under_review


@dataclass(kw_only=True)
class MaintenanceRuleCanOnlyBeResubmittedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能重新送出自己建立的維護規則"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The maintenance rule to check"}
    )
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintenance_rule.created_event is None
            or self.maintenance_rule.created_event.trigger_by_id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyDraftMaintenanceRuleCanBeResubmittedRule(BusinessRule):
    _message: str = "維護規則非草稿狀態不能被重新送出"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.status != MaintenanceRuleStatus.draft


@dataclass(kw_only=True)
class OverdueMaintenanceRuleCannotBeResubmittedRule(BusinessRule):
    _message: str = "逾期的維護規則不能被重新送出"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.is_overdue


@dataclass(kw_only=True)
class MaintenanceRuleCanOnlyBeUpdatedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能更新自己建立的維護規則"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The maintenance rule to check"}
    )
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintenance_rule.created_event is None
            or self.maintenance_rule.created_event.trigger_by_id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyDraftOrRejectedMaintenanceRuleCanBeUpdatedRule(BusinessRule):
    _message: str = "僅有草稿或拒絕狀態的維護規則能被更新"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the work order to check"}
    )

    @override
    def is_broken(self) -> bool:
        return (
            self.maintenance_rule.status != MaintenanceRuleStatus.draft
            and self.maintenance_rule.status != MaintenanceRuleStatus.rejected
        )


@dataclass(kw_only=True)
class MaintenanceRuleCanOnlyBeDeletedByCreatorRule(BusinessRule):
    _message: str = "使用者僅能刪除自己建立的維護規則"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The maintenance rule to check"}
    )
    current_user_id: GenericUUID = field(metadata={"description": "The ID of the current user"})

    @override
    def is_broken(self) -> bool:
        return (
            self.maintenance_rule.created_event is None
            or self.maintenance_rule.created_event.trigger_by_id != self.current_user_id
        )


@dataclass(kw_only=True)
class OnlyDraftMaintenanceRuleCanBeDeletedRule(BusinessRule):
    _message: str = "僅有草稿狀態的維護規則能被刪除"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the maintenance rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.status != MaintenanceRuleStatus.draft


@dataclass(kw_only=True)
class OnlyUnderReviewMaintenanceRuleCanBeApprovedRule(BusinessRule):
    _message: str = "僅有審核中狀態的維護規則能被批準"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the maintenance rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.status != MaintenanceRuleStatus.under_review


@dataclass(kw_only=True)
class OnlyUnderReviewMaintenanceRuleCanBeRejectedRule(BusinessRule):
    _message: str = "僅有審核中狀態的維護規則能被拒絕"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the maintenance rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.status != MaintenanceRuleStatus.under_review


@dataclass(kw_only=True)
class OnlyRejectedMaintenanceRuleCanAddRejectMessageRule(BusinessRule):
    _message: str = "僅有拒絕狀態的維護規則能被添加拒絕原因"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the maintenance rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.status != MaintenanceRuleStatus.rejected


@dataclass(kw_only=True)
class OnlyApprovedMaintenanceRuleCanBeCancelledRule(BusinessRule):
    _message: str = "僅有批準狀態的維護規則能被撤銷"

    maintenance_rule: "MaintenanceRule" = field(
        metadata={"description": "The status of the maintenance rule to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.maintenance_rule.status != MaintenanceRuleStatus.approved


@dataclass(kw_only=True)
class OnlyFutureNotificationCanBeAddedRule(BusinessRule):
    _message: str = "僅有當下之後的通知才能被添加"

    dispatched_at: datetime = field(metadata={"description": "The dispatched at to check"})
    dispatch_notify_config: NotificationConfig = field(
        metadata={"description": "The dispatch notify config to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.dispatched_at - self.dispatch_notify_config.delta < datetime.now()
