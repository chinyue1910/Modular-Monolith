from datetime import datetime
from ipaddress import IPv4Address

from pydantic import BaseModel, ConfigDict

from src.seedwork.domain.value_objects import GenericUUID


class GatewayInfo(BaseModel):
    id: GenericUUID
    name: str
    vendor: str | None = None
    description: str | None = None
    client_id: str | None = None
    ip: str | None = None

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class GatewayResponse(GatewayInfo):
    plant_id: GenericUUID
    plant_name: str | None = None
    created_at: datetime
    creator: str | None = None

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class CreateGateway(BaseModel):
    client_id: str
    username: str
    peername: IPv4Address
    topic: str


class UpdateGateway(BaseModel):
    name: str
    vendor: str | None = None
    description: str | None = None
