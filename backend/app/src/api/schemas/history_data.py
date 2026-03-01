from datetime import datetime

from pydantic import BaseModel, Field, field_serializer

from src.seedwork.domain.value_objects import GenericUUID


class SensorTagInfo(BaseModel):
    id: GenericUUID = Field(..., description="感測標籤 ID")
    name: str = Field(..., description="感測標籤名稱")


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="設備 ID")
    name: str = Field(..., description="設備名稱")
    sensor_tags: list[SensorTagInfo] = Field(..., description="感測標籤列表")


class RawDataInfo(BaseModel):
    timestamp: datetime = Field(..., description="時間戳")
    value: float | None = Field(None, description="數值")

    @field_serializer("timestamp")
    def serialize_timestamp(self, timestamp: datetime) -> str:
        return timestamp.strftime("%Y-%m-%d %H:%M:%S")
