from pydantic import BaseModel, Field
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.work_order.domain.value_objects import WorkOrderStatus, WorkOrderType
from datetime import datetime


class WorkOrderInfo(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    type: WorkOrderType = Field(..., description="工單類型")
    status: WorkOrderStatus = Field(..., description="工單狀態")
    title: str = Field(..., description="工單標題")
    remark: str | None = Field(None, description="備註")
    device_name: str | None = Field(None, description="設備名稱")
    assignee_name: str | None = Field(None, description="受派人名稱")
    dispatch_time: datetime = Field(..., description="派工時間")
    expect_completed_time: datetime | None = Field(None, description="預計完成時間")
