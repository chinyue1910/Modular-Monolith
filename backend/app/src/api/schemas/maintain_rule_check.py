from datetime import datetime, time

from pydantic import BaseModel, Field
from typing import Literal

from src.modules.work_order.domain.value_objects import EndRuleType, IntervalUnit, RecurrenceType
from src.seedwork.domain.value_objects import GenericUUID


class MaintainRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="維護規則 ID")
    title: str = Field(..., description="維護規則名稱")p
    info: str = Field(..., description="工單內容")
    device_name: str = Field(..., description="相關設備名稱")
    rejected_message: str | None = Field(None, description="拒絕訊息")
    created_at: datetime = Field(..., description="建立時間")
    reviewed_at: datetime | None = Field(None, description="審核時間")
    cancelled_work_orders: int = Field(default=0, description="已取消工單數量")
    remain_status: Literal["ongoing", "terminated", None] = Field(None, description="剩餘狀態")
    creator: str = Field(..., description="建立者")
    is_overdue: bool = Field(False, description="是否逾期")
    remark: str | None = Field(None, description="備註")


class CreateMaintainRule(BaseModel):
    title: str = Field(..., description="維護規則名稱")
    info: str = Field(..., description="工單內容")
    device_id: GenericUUID = Field(..., description="相關設備 ID")
    remark: str | None = Field(None, description="備註")
    start_time: datetime = Field(default_factory=datetime.now, description="開始時間")
    dispatch_time: time = Field(default_factory=datetime.now().time, description="派工時間")
    recurrence_type: RecurrenceType = Field(..., description="重複規則類型")
    recurrence_period: int | None = Field(None, description="重複規則間隔")
    recurrence_unit: IntervalUnit | None = Field(None, description="重複規則間隔單位")
    end_rule_type: EndRuleType = Field(..., description="結束規則類型")
    end_rule_value: int | datetime | None = Field(None, description="結束規則值")


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="設備 ID")
    name: str = Field(..., description="設備名稱")
