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
    creator: str | None = Field(None, description="建立者")

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")})


class CreateGateway(BaseModel):
    client_id: str = Field(..., description="Client ID")
    username: str = Field(..., description="使用者名稱")
    peername: IPv4Address = Field(..., description="IP 位址")
    topic: str = Field(..., description="主題名稱")


class UpdateGateway(BaseModel):
    name: str = Field(..., description="收集器名稱")
    vendor: str | None = Field(None, description="廠商")
    description: str | None = Field(None, description="描述")
