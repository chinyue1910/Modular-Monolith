from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Self
from fastapi.encoders import jsonable_encoder
from ipaddress import IPv4Address
from uuid import UUID


class PlantInfo(BaseModel):
    id: UUID
    name: str
    city: str | None = None


class PlantResponse(PlantInfo):
    plant_uid: str
    country: str | None = None
    state: str | None = None
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    created_at: datetime
    creator: str | None = None

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")})


class UpdatePlant(BaseModel):
    name: str
    country: str | None = None
    state: str | None = None
    city: str | None = None
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    remark: str | None = None


class CreatePlant(UpdatePlant):
    plant_uid: str
    tenant_id: UUID | None = None