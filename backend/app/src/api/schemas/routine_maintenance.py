from datetime import datetime

from pydantic import BaseModel, Field, field_serializer

from src.modules.work_order.domain.value_objects import WorkOrderStatus
from src.seedwork.domain.value_objects import GenericUUID


class WorkOrderInfo(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    status: WorkOrderStatus = Field(..., description="工單狀態")
    info: str = Field(..., description="工單標題")
    device_name: str | None = Field(None, description="設備名稱")
    plant_name: str | None = Field(None, description="廠區名稱")
    assignee_name: str | None = Field(None, description="受派人名稱")
    dispatched_at: datetime = Field(..., description="派工時間")
    expect_completed_at: datetime | None = Field(None, description="預計完成時間")
    created_at: datetime = Field(..., description="建立時間")
    updated_at: datetime = Field(..., description="更新時間")
    approved_at: datetime | None = Field(None, description="核准時間")
    completed_at: datetime | None = Field(None, description="完成時間")
    cancelled_at: datetime | None = Field(None, description="關閉時間")
    creator: str = Field(..., description="建立者")
    is_overdue: bool = Field(False, description="是否逾期")
    remark: str | None = Field(None, description="備註")

    @field_serializer(
        "dispatched_at",
        "expect_completed_at",
        "created_at",
        "updated_at",
        "approved_at",
        "completed_at",
        "cancelled_at",
    )
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return None if value is None else value.strftime("%Y-%m-%d %H:%M:%S")


class WorkOrderResponse(BaseModel):
    id: GenericUUID = Field(..., description="工單 ID")
    status: WorkOrderStatus = Field(..., description="工單狀態")
    info: str = Field(..., description="工單標題")
    device_name: str | None = Field(None, description="設備名稱")
    plant_name: str | None = Field(None, description="廠區名稱")
    assignee_name: str | None = Field(None, description="受派人名稱")
    dispatched_at: datetime = Field(..., description="派工時間")
    expect_completed_at: datetime | None = Field(None, description="預計完成時間")
    picture_ids: list[GenericUUID] = Field(default_factory=list, description="照片")
    remark: str | None = Field(None, description="備註")

    @field_serializer("dispatched_at", "expect_completed_at")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return None if value is None else value.strftime("%Y-%m-%d %H:%M:%S")


class UpdateCacheWorkOrder(BaseModel):
    info: str = Field(..., description="特例資訊")
    device_id: GenericUUID = Field(..., description="特例相關設備")
    dispatched_at: datetime = Field(..., description="特例派工時間")
    is_cancelled: bool = Field(default=False, description="是否取消這次排程")
    remark: str | None = Field(None, description="備註")


class AssignWorker(BaseModel):
    expect_completed_at: datetime | None = Field(None, description="預計完成時間")
    assignee: str | None = Field(None, description="受派人")
    remark: str | None = Field(None, description="備註")
    picture_ids: list[GenericUUID] | None = Field(default=None, description="照片")
