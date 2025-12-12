from datetime import datetime
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field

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

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class UpdateSensorTag(BaseModel):
    name: str = Field(description="點位名稱")
    control: bool | None = Field(None, description="是否可控")
