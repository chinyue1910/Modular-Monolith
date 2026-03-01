from datetime import datetime

from pydantic import BaseModel, Field, field_serializer

from src.seedwork.domain.value_objects import GenericUUID


class NodeInfo(BaseModel):
    id: GenericUUID = Field(..., description="群組 ID")
    name: str = Field(..., description="群組名稱")


class DeviceTypeInfo(BaseModel):
    en_name: str = Field(..., description="Device 類型英文名稱")
    zh_name: str = Field(..., description="Device 類型中文名稱")


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="Device ID")
    name: str = Field(..., description="Device 名稱")
    connected: bool = Field(..., description="Device 是否 Online")
    device_type: str = Field(..., description="Device 類型")
    plant_name: str | None = Field(None, description="所屬案場名稱")
    updated_at: datetime = Field(..., description="更新時間")

    @field_serializer("updated_at")
    def serialize_updated_at(self, updated_at: datetime) -> str:
        return updated_at.strftime("%Y-%m-%d %H:%M:%S")


class UptimeInfo(BaseModel):
    timestamp: datetime = Field(..., description="時間戳")
    connected: bool = Field(..., description="是否連線")

    @field_serializer("timestamp")
    def serialize_timestamp(self, timestamp: datetime) -> str:
        return timestamp.strftime("%Y-%m-%d %H:%M:%S")
