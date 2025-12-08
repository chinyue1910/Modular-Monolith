from datetime import datetime, time

from pydantic import BaseModel, Field

from src.modules.work_order.domain.value_objects import EndRuleType, IntervalUnit, RecurrenceType
from src.seedwork.domain.value_objects import GenericUUID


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
