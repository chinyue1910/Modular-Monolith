from dataclasses import dataclass, field
from datetime import datetime, time

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import WorkOrderType, RecurrenceType, IntervalUnit, EndRuleType


@dataclass(kw_only=True)
class MaintainRuleCreatedEvent(DomainEvent):
    work_order_type: WorkOrderType = field(metadata={"description": "工單類型"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    title: str = field(metadata={"description": "維護規則標題"})
    start_at: datetime = field(metadata={"description": "開始時間"})
    dispatch_at: time = field(metadata={"description": "派工時間"})
    info: str = field(metadata={"description": "工單內容"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    recurrence_type: RecurrenceType | None = field(metadata={"description": "重複規則類型"})
    recurrence_period: int | None = field(default=None, metadata={"description": "重複規則間隔"})
    recurrence_unit: IntervalUnit | None = field(metadata={"description": "重複規則間隔單位"})
    end_rule_type: EndRuleType | None = field(metadata={"description": "結束規則類型"})
    end_rule_value: int | datetime | None = field(
        default=None, metadata={"description": "結束規則值"}
    )
    created_by_id: GenericUUID = field(metadata={"description": "建立者 ID"})

    def __post_init__(self):
        match self.recurrence_type:
            case RecurrenceType.interval_days:
                if not self.recurrence_period or not self.recurrence_unit:
                    raise ValueError(
                        "IntervalDaysRule requires recurrence_period and recurrence_unit"
                    )
            case RecurrenceType.running_hours:
                if not isinstance(self.recurrence_period, int):
                    raise ValueError("RunningHoursRule requires recurrence_period as hours (int)")
            case _:
                pass

        match self.end_rule_type:
            case EndRuleType.times:
                if not isinstance(self.end_rule_value, int):
                    raise ValueError("TimesEndRule requires end_rule_value as times (int)")
            case EndRuleType.until:
                if not isinstance(self.end_rule_value, datetime):
                    raise ValueError("UntilEndRule requires end_rule_value as until (datetime)")
            case _:
                pass


@dataclass(kw_only=True)
class MaintainRuleExceptionCreatedEvent(DomainEvent):
    recurrence_at: datetime = field(metadata={"description": "重複規則時間"})
    info: str = field(metadata={"description": "工單內容"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    dispatch_at: datetime = field(metadata={"description": "派工時間"})
    is_cancelled: bool = field(metadata={"description": "是否取消該次任務"})


@dataclass(kw_only=True)
class MaintainRuleUpdatedEvent(DomainEvent):
    title: str = field(metadata={"description": "維護規則標題"})
    info: str = field(metadata={"description": "工單內容"})
    start_at: datetime = field(metadata={"description": "開始時間"})
    dispatch_at: time = field(metadata={"description": "派工時間"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    recurrence_period: int | None = field(default=None, metadata={"description": "重複規則間隔"})
    recurrence_unit: IntervalUnit | None = field(metadata={"description": "重複規則間隔單位"})
    end_rule_type: EndRuleType | None = field(metadata={"description": "結束規則類型"})
    end_rule_value: int | datetime | None = field(
        default=None, metadata={"description": "結束規則值"}
    )
    updated_by_id: GenericUUID = field(metadata={"description": "更新者 ID"})


@dataclass(kw_only=True)
class MaintainRuleRevokedEvent(DomainEvent):
    revoked_by_id: GenericUUID = field(metadata={"description": "撤銷者 ID"})


@dataclass(kw_only=True)
class MaintainRuleResubmittedEvent(DomainEvent):
    resubmitted_by_id: GenericUUID = field(metadata={"description": "重新提交者 ID"})


@dataclass(kw_only=True)
class MaintainRuleDeletedEvent(DomainEvent):
    deleted_by_id: GenericUUID = field(metadata={"description": "刪除者 ID"})


@dataclass(kw_only=True)
class MaintainRuleApprovedEvent(DomainEvent):
    approved_by_id: GenericUUID = field(metadata={"description": "審核者 ID"})


@dataclass(kw_only=True)
class MaintainRuleRejectedEvent(DomainEvent):
    message: str = field(metadata={"description": "拒絕原因"})
    rejected_by_id: GenericUUID = field(metadata={"description": "拒絕者 ID"})


@dataclass(kw_only=True)
class MaintainRuleAddRejectMessageEvent(DomainEvent):
    message: str = field(metadata={"description": "拒絕原因"})
    created_by_id: GenericUUID = field(metadata={"description": "建立者 ID"})


@dataclass(kw_only=True)
class MaintainRuleCancelEvent(DomainEvent):
    cancelled_by_id: GenericUUID = field(metadata={"description": "撤銷者 ID"})


@dataclass(kw_only=True)
class WorkOrderCreatedEvent(DomainEvent):
    maintain_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    work_order_type: WorkOrderType = field(metadata={"description": "工單類型"})
    device_id: GenericUUID = field(metadata={"description": "相關設備 ID"})
    info: str = field(metadata={"description": "工單標題"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    dispatch_at: datetime = field(
        default_factory=datetime.now, metadata={"description": "派工時間"}
    )


@dataclass(kw_only=True)
class WorkOrderAssignedEvent(DomainEvent):
    assignee: str | None = field(metadata={"description": "受派人"})
    expect_completed_at: datetime | None = field(metadata={"description": "預計完成時間"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    def __post_init__(self):
        if self.expect_completed_at and self.expect_completed_at < datetime.now():
            raise ValueError("expect_completed_at cannot be in the past")


@dataclass(kw_only=True)
class WorkOrderImageUploadedEvent(DomainEvent):
    image_id: GenericUUID = field(metadata={"description": "圖片 ID"})


@dataclass(kw_only=True)
class WorkOrderStartedEvent(DomainEvent):
    remark: str | None = field(default=None, metadata={"description": "備註"})


@dataclass(kw_only=True)
class WorkOrderCompletedEvent(DomainEvent):
    remark: str | None = field(default=None, metadata={"description": "備註"})


@dataclass(kw_only=True)
class WorkOrderCancelledEvent(DomainEvent):
    message: str | None = field(default=None, metadata={"description": "備註"})
