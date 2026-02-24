from datetime import datetime

from pydantic import BaseModel, Field, field_serializer

from src.seedwork.domain.value_objects import GenericUUID
from src.modules.alarm.domain.value_objects import AlertSeverity


class ObservedValue(BaseModel):
    device_name: str | None = Field(..., description="設備名稱")
    data_type: str | None = Field(..., description="點位名稱")
    value: float | None = Field(..., description="數值")


class AlertRecordInfo(BaseModel):
    id: GenericUUID = Field(..., description="告警紀錄 ID")
    alert_severity: AlertSeverity = Field(..., description="告警嚴重性")
    message: str = Field(..., description="告警訊息")
    code: str = Field(..., description="告警代碼")
    plant_name: str | None = Field(..., description="廠區名稱")
    observed_values: list[ObservedValue] = Field(..., description="觀測數值")
    timestamp: datetime = Field(..., description="時間")
    acked: bool = Field(..., description="是否已確認")
    has_work_order: bool = Field(..., description="是否有工單")
    acked_at: datetime | None = Field(..., description="確認時間")
    acked_by_name: str | None = Field(..., description="確認人")
    alert_rule_description: str | None = Field(..., description="告警規則描述")
    acked_message: str | None = Field(..., description="確認訊息")

    @field_serializer("timestamp", "acked_at")
    def serialize_timestamp(self, timestamp: datetime | None) -> str | None:
        return timestamp.strftime("%Y-%m-%d %H:%M:%S") if timestamp else None


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="設備 ID")
    name: str = Field(..., description="設備名稱")
