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


class StationInfo(BaseModel):
    id: int
    name: str
    remark: str | None = None

    model_config = ConfigDict(from_attributes=True)


class StationResponse(StationInfo):
    plant_id: int
    plant_name: str | None = None
    created_at: datetime
    creator: str | None = None

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class CreateStation(BaseModel):
    name: str
    remark: str | None = None


class UpdateStation(CreateStation): ...


class GatewayInfo(BaseModel):
    id: int
    name: str
    vendor: str | None = None
    description: str | None = None
    client_id: str | None = None
    ip: str | None = None

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class GatewayResponse(GatewayInfo):
    plant_id: int
    plant_name: str | None = None
    created_at: datetime
    creator: str | None = None

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class CreateGateway(BaseModel):
    name: str
    vendor: str | None = None
    description: str | None = None
    client_id: str | None = None
    ip: IPv4Address | None = None


class UpdateGateway(CreateGateway): ...


class DeviceInfo(BaseModel):
    id: int
    name: str
    station_name: str
    type: DeviceType
    remark: str | None = None

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm(cls, device: "Node") -> Self:
        return cls(**jsonable_encoder(device), station_name=device.station_name)


class DeviceResponse(DeviceInfo):
    plant_id: int
    plant_name: str | None = None
    created_at: datetime
    creator: str | None = None

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class CreateDevice(BaseModel):
    name: str
    type: DeviceType
    remark: str | None = None


class UpdateDevice(CreateDevice): ...


class BindingTagInfo(BaseModel):
    id: int
    name: str | None = None
    tag_uid: str
    column: str | None = None
    topic: str
    control: bool
    group: str
    gateway_name: str | None = None

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm(cls, tag: "Tag") -> Self:
        return cls(**jsonable_encoder(tag), gateway_name=tag.gateway_name)


class DeviceBindingTagInfo(BaseModel):
    id: int
    name: str
    plant_name: str
    station_name: str
    binding_tags: list[BindingTagInfo] = []

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm(cls, device: "Node") -> Self:
        return cls(
            **jsonable_encoder(device),
            plant_name=device.plant_name,
            station_name=device.station_name,
            binding_tags=[BindingTagInfo.from_orm(tag) for tag in device.tags if tag.is_binding],
        )


class UnbindingTagInfo(BaseModel):
    id: int
    plant_name: str
    tag_uid: str
    topic: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )

    @classmethod
    def from_orm(cls, tag: "Tag") -> Self:
        return cls(**jsonable_encoder(tag), plant_name=tag.plant_name)


class TagInfo(BaseModel):
    id: int
    tag_uid: str
    name: str
    column: str
    topic: str
    gateway_id: int


class TagResponse(BindingTagInfo):
    plant_id: int
    plant_name: str
    station_name: str
    gateway_name: str
    device_name: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class UpdateTag(BaseModel):
    device_id: int


class BindingTag(BaseModel):
    tag_id: int
    column: str
    name: str
    gateway_id: int
