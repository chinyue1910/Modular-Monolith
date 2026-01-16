from datetime import datetime

from pydantic import BaseModel, field_serializer, Field

from src.seedwork.domain.value_objects import GenericUUID


class GatewayInfo(BaseModel):
    id: GenericUUID = Field(..., description="收集器 ID")
    name: str = Field(..., description="收集器名稱")
    vendor: str = Field(description="廠商")
    description: str | None = Field(None, description="描述")
    client_id: str = Field(description="Client ID")


class GatewayResponse(GatewayInfo):
    plant_id: GenericUUID = Field(..., description="案場 ID")
    plant_name: str = Field(description="案場名稱")
    created_at: datetime = Field(..., description="建立時間")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class UpdateGateway(BaseModel):
    description: str | None = Field(None, description="描述")
