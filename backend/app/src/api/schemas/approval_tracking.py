from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, Field, model_validator, field_serializer

from src.modules.work_order.domain.value_objects import EndRuleType, IntervalUnit, RecurrenceType
from src.seedwork.domain.value_objects import GenericUUID


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="設備 ID")
    name: str = Field(..., description="設備名稱")


class UnderReviewMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    created_at: datetime = Field(..., description="建立時間")
    is_overdue: bool = Field(False, description="是否逾期")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class RejectedMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    rejected_message: str | None = Field(None, description="拒絕訊息")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    created_at: datetime = Field(..., description="建立時間")
    reviewed_at: datetime | None = Field(None, description="審核時間")
    is_overdue: bool = Field(False, description="是否逾期")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")

    @field_serializer("reviewed_at")
    def serialize_reviewed_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class DraftMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    created_at: datetime = Field(..., description="建立時間")
    is_overdue: bool = Field(False, description="是否逾期")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class ApprovedMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    created_at: datetime = Field(..., description="建立時間")
    reviewed_at: datetime | None = Field(None, description="審核時間")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")

    @field_serializer("reviewed_at")
    def serialize_reviewed_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class CancelledMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    cancelled_work_orders: int = Field(..., description="已關閉的工單數量")
    remain_status: Literal["ongoing", "terminated"] | None = Field(..., description="狀態")
    cancelled_at: datetime | None = Field(None, description="關閉時間")

    @field_serializer("cancelled_at")
    def serialize_cancelled_at(self, value: datetime | None) -> str | None:
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


class CancelledWorkOrderInfo(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    device_name: str = Field(..., description="相關設備名稱")
    dispatched_at: datetime = Field(..., description="派工時間")
    cancelled_at: datetime | None = Field(None, description="關閉時間")
    canceller: str | None = Field(None, description="關閉者")
    cancelled_message: str | None = Field(None, description="關閉原因")

    @field_serializer("dispatched_at")
    def serialize_dispatched_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")

    @field_serializer("cancelled_at")
    def serialize_cancelled_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class CancelledMaintenanceRuleResponse(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    reccurrence_type: RecurrenceType | None = Field(None, description="重複規則類型")
    remain_status: Literal["ongoing", "terminated"] | None = Field(..., description="狀態")
    cancelled_at: datetime | None = Field(None, description="關閉時間")
    cancelled_message: str | None = Field(None, description="關閉原因")
    canceller: str | None = Field(None, description="關閉者")
    cancelled_work_orders: list[CancelledWorkOrderInfo] = Field(
        default_factory=list, description="已關閉的工單"
    )

    @field_serializer("cancelled_at")
    def serialize_cancelled_at(self, value: datetime | None) -> str | None:
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


class MaintenanceRuleResponse(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_id: GenericUUID = Field(..., description="相關設備 ID")
    device_name: str = Field(..., description="相關設備名稱")
    plant_name: str = Field(..., description="相關廠區名稱")
    remark: str | None = Field(None, description="備註")
    recurrence_type: RecurrenceType | None = Field(None, description="重複規則類型")
    recurrence_period: int | None = Field(None, description="重複規則間隔")
    recurrence_unit: IntervalUnit | None = Field(None, description="重複規則間隔單位")
    start_at: date = Field(..., description="開始時間")
    end_rule_type: EndRuleType | None = Field(None, description="結束規則類型")
    end_rule_value: int | date | None = Field(None, description="結束規則值")
    dispatched_at: time = Field(..., description="派工時間")

    @field_serializer("dispatched_at")
    def serialize_dispatched_at(self, value: time) -> str:
        return value.strftime("%H:%M:%S")


class AuditLogResponse(BaseModel):
    id: GenericUUID = Field(..., description="審核日誌 ID")
    action: str = Field(..., description="審核動作")
    occurred_on: datetime = Field(..., description="審核時間")
    occurred_by: str = Field(..., description="審核者")
    reason: str | None = Field(None, description="審核原因")

    @field_serializer("occurred_on")
    def serialize_occurred_on(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class CreateMaintenanceRule(BaseModel):
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_id: GenericUUID = Field(..., description="相關設備 ID")
    remark: str | None = Field(None, description="備註")
    start_at: date = Field(default_factory=date.today, ge=date.today(), description="開始時間")
    dispatched_at: time = Field(default_factory=datetime.now().time, description="派工時間")
    recurrence_type: RecurrenceType | None = Field(None, description="重複規則類型")
    recurrence_period: int | None = Field(None, description="重複規則間隔")
    recurrence_unit: IntervalUnit | None = Field(None, description="重複規則間隔單位")
    end_rule_type: EndRuleType | None = Field(None, description="結束規則類型")
    end_rule_value: int | date | None = Field(None, description="結束規則值")

    @model_validator(mode="after")
    def validate_end_rule_value(self) -> "CreateMaintenanceRule":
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
        return self


class CreateWorkOrder(BaseModel):
    info: str = Field(..., description="工單內容")
    device_id: GenericUUID = Field(..., description="相關設備 ID")
    remark: str | None = Field(None, description="備註")
    start_at: date = Field(default_factory=date.today, ge=date.today(), description="開始時間")
    dispatched_at: time = Field(default_factory=datetime.now().time, description="派工時間")


class UpdateMaintenanceRule(BaseModel):
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_id: GenericUUID = Field(..., description="相關設備 ID")
    remark: str | None = Field(None, description="備註")
    start_at: date = Field(ge=date.today(), description="開始時間")
    dispatched_at: time = Field(..., description="派工時間")
    recurrence_period: int | None = Field(None, description="重複規則間隔")
    recurrence_unit: IntervalUnit | None = Field(None, description="重複規則間隔單位")
    end_rule_type: EndRuleType | None = Field(None, description="結束規則類型")
    end_rule_value: int | date | None = Field(None, description="結束規則值")


class UpdatePlantNotification(BaseModel):
    email_notify: bool = Field(..., description="email 通知")
    line_notify: bool = Field(..., description="line 通知")
    reject_notify: bool = Field(..., description="拒絕通知")
    dispatch_notify: bool = Field(..., description="派工通知")
    dispatch_offset_minutes: int | None = Field(None, description="派工通知偏移分鐘")
    dispatch_notify_at: time | None = Field(None, description="派工通知時間")
    overdue_notify: bool = Field(..., description="逾期通知")
    overdue_offset_minutes: int | None = Field(None, description="逾期通知偏移分鐘")
    overdue_notify_at: time | None = Field(None, description="逾期通知時間")
    cancel_notify: bool = Field(..., description="關閉通知")

    @model_validator(mode="after")
    def validate_notify_at(self) -> "UpdatePlantNotification":
        if self.dispatch_notify and not self.dispatch_offset_minutes:
            raise ValueError("dispatch_offset_minutes is required when dispatch_notify is True")

        if (
            self.dispatch_offset_minutes
            and self.dispatch_offset_minutes >= 60 * 24
            and not self.dispatch_notify_at
        ):
            raise ValueError(
                "dispatch_notify_at is required when dispatch_offset_minutes is greater than or equal to 60 * 24"
            )

        if self.overdue_notify and not self.overdue_offset_minutes:
            raise ValueError("overdue_offset_minutes is required when overdue_notify is True")

        if (
            self.overdue_offset_minutes
            and self.overdue_offset_minutes >= 60 * 24
            and not self.overdue_notify_at
        ):
            raise ValueError(
                "overdue_notify_at is required when overdue_offset_minutes is greater than or equal to 60 * 24"
            )
        return self


class PlantNotificationResponse(UpdatePlantNotification):
    id: GenericUUID = Field(..., description="案場 ID")
