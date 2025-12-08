from pydantic import BaseModel, Field
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.work_order.domain.value_objects import WorkOrderStatus, WorkOrderType
from datetime import datetime
from src.modules.work_order.domain.value_objects import EndRuleType, IntervalUnit, RecurrenceType


class WorkOrderInfo(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    type: WorkOrderType = Field(..., description="工單類型")
    status: WorkOrderStatus = Field(..., description="工單狀態")
    title: str = Field(..., description="工單標題")
    device_name: str | None = Field(None, description="設備名稱")
    assignee_name: str | None = Field(None, description="受派人名稱")
    dispatch_time: datetime = Field(..., description="派工時間")
    expect_completed_time: datetime | None = Field(None, description="預計完成時間")
    created_at: datetime = Field(..., description="建立時間")
    updated_at: datetime = Field(..., description="更新時間")
    approved_time: datetime | None = Field(None, description="核准時間")
    completed_time: datetime | None = Field(None, description="完成時間")
    cancelled_time: datetime | None = Field(None, description="取消時間")
    creator: str = Field(..., description="建立者")
    is_overdue: bool = Field(False, description="是否逾期")
    remark: str | None = Field(None, description="備註")


class WorkOrderResponse(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    type: WorkOrderType = Field(..., description="工單類型")
    status: WorkOrderStatus = Field(..., description="工單狀態")
    title: str = Field(..., description="工單標題")
    device_name: str | None = Field(None, description="設備名稱")
    plant_name: str | None = Field(None, description="廠區名稱")
    assignee_name: str | None = Field(None, description="受派人名稱")
    dispatch_time: datetime = Field(..., description="派工時間")
    expect_completed_time: datetime | None = Field(None, description="預計完成時間")
    pictures: list[GenericUUID] = Field(default_factory=list, description="照片")
    remark: str | None = Field(None, description="備註")


class AssignWorker(BaseModel):
    expect_complete_time: datetime | None = Field(None, description="預計完成時間")
    assignee: str | None = Field(None, description="受派人")
    remark: str | None = Field(None, description="備註")


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="設備 ID")
    name: str = Field(..., description="設備名稱")
