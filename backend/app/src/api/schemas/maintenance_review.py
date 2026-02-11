from datetime import datetime, time, date
from typing import Literal

from pydantic import BaseModel, Field, field_serializer

from src.seedwork.domain.value_objects import GenericUUID
from src.modules.work_order.domain.value_objects import EndRuleType, IntervalUnit, RecurrenceType


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="設備 ID")
    name: str = Field(..., description="設備名稱")


class UserInfo(BaseModel):
    id: GenericUUID = Field(description="使用者 ID")
    name: str = Field(description="使用者名稱")


class UnderReviewMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    creator: str | None = Field(None, description="建立者")
    created_at: datetime = Field(..., description="建立時間")
    is_overdue: bool = Field(False, description="是否逾期")

    @field_serializer("created_at")
    def serialize_datetime(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class RejectedMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    rejected_message: str | None = Field(None, description="拒絕訊息")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    creator: str | None = Field(None, description="建立者")
    created_at: datetime = Field(..., description="建立時間")
    reviewed_at: datetime | None = Field(None, description="審核時間")
    is_overdue: bool = Field(False, description="是否逾期")

    @field_serializer("created_at", "reviewed_at")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return None if value is None else value.strftime("%Y-%m-%d %H:%M:%S")


class ApprovedMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    creator: str | None = Field(None, description="建立者")
    created_at: datetime = Field(..., description="建立時間")
    reviewed_at: datetime | None = Field(None, description="審核時間")

    @field_serializer("created_at", "reviewed_at")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return None if value is None else value.strftime("%Y-%m-%d %H:%M:%S")


class CancelledMaintenanceRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    creator: str | None = Field(None, description="建立者")
    cancelled_work_orders: int = Field(..., description="已關閉的工單數量")
    remain_status: Literal["ongoing", "terminated"] | None = Field(..., description="狀態")
    cancelled_at: datetime | None = Field(None, description="關閉時間")

    @field_serializer("cancelled_at")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return None if value is None else value.strftime("%Y-%m-%d %H:%M:%S")


class CancelledWorkOrderInfo(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    device_name: str = Field(..., description="相關設備名稱")
    dispatched_at: datetime = Field(..., description="派工時間")
    cancelled_at: datetime | None = Field(None, description="關閉時間")
    canceller: str | None = Field(None, description="關閉者")
    cancelled_message: str | None = Field(None, description="關閉原因")

    @field_serializer("dispatched_at", "cancelled_at")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return None if value is None else value.strftime("%Y-%m-%d %H:%M:%S")


class CancelledMaintenanceRuleResponse(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    reccurrence_type: RecurrenceType | None = Field(None, description="重複規則類型")
    remain_status: Literal["ongoing", "terminated"] | None = Field(..., description="狀態")
    cancelled_at: datetime | None = Field(None, description="關閉時間")
    cancelled_message: str | None = Field(None, description="關閉原因")
    canceller: str | None = Field(None, description="關閉者")
    cancelled_work_orders: list[CancelledWorkOrderInfo] = Field(
        default_factory=list, description="已關閉的工單數量"
    )

    @field_serializer("cancelled_at")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return None if value is None else value.strftime("%Y-%m-%d %H:%M:%S")


class MaintenanceRuleResponse(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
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

    @field_serializer("start_at", "end_rule_value")
    def serialize_date(self, value: int | date | None) -> int | str | None:
        if isinstance(value, int):
            return value
        elif isinstance(value, date):
            return value.strftime("%Y-%m-%d")
        else:
            return None

    @field_serializer("dispatched_at")
    def serialize_time(self, value: time | None) -> str | None:
        return None if value is None else value.strftime("%H:%M:%S")


class AuditLogResponse(BaseModel):
    id: GenericUUID = Field(..., description="審核日誌 ID")
    action: str = Field(..., description="審核動作")
    occurred_on: datetime = Field(..., description="審核時間")
    occurred_by: str = Field(..., description="審核者")
    reason: str | None = Field(None, description="審核原因")

    @field_serializer("occurred_on")
    def serialize_datetime(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class CancelWorkOrder(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    message: str = Field(..., description="關閉原因")


class CancelMaintenanceRule(BaseModel):
    message: str = Field(..., description="關閉原因")
    cancelled_work_orders: list[CancelWorkOrder] = Field(
        default_factory=list, description="要關閉的工單"
    )
