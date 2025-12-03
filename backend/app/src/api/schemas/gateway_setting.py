from datetime import datetime
from ipaddress import IPv4Address

from pydantic import BaseModel, ConfigDict, Field

from src.seedwork.domain.value_objects import GenericUUID


class GatewayInfo(BaseModel):
    id: GenericUUID = Field(..., description="收集器 ID")
    name: str = Field(..., description="收集器名稱")
    vendor: str | None = Field(None, description="廠商")
    description: str | None = Field(None, description="描述")
    client_id: str | None = Field(None, description="Client ID")
    ip: str | None = Field(None, description="IP 位址")

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")})


class GatewayResponse(GatewayInfo):
    plant_id: GenericUUID = Field(..., description="案場 ID")
    plant_name: str = Field(description="案場名稱")
    created_at: datetime = Field(..., description="建立時間")

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")})


class UpdateGateway(BaseModel):
    name: str = Field(..., description="收集器名稱")
    vendor: str | None = Field(None, description="廠商")
    description: str | None = Field(None, description="描述")
