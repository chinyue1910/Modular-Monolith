from datetime import datetime

from pydantic import BaseModel, field_serializer, Field

from src.seedwork.domain.value_objects import GenericUUID


class SensorTagInfo(BaseModel):
    id: GenericUUID = Field(..., description="點位 ID")
    name: str | None = Field(None, description="點位名稱")
    topic: str = Field(..., description="點位主題")
    control: bool | None = Field(..., description="是否可控")


class SensorTagResponse(SensorTagInfo):
    plant_id: GenericUUID = Field(..., description="案場 ID")
    plant_name: str = Field(..., description="案場名稱")
    gateway_name: str = Field(..., description="所屬收集器名稱")
    created_at: datetime = Field(..., description="建立時間")
    updated_at: datetime = Field(..., description="更新時間")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")

    @field_serializer("updated_at")
    def serialize_updated_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class UpdateSensorTag(BaseModel):
    name: str = Field(description="點位名稱")
    control: bool | None = Field(None, description="是否可控")
