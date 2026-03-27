from dataclasses import dataclass
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID, DeviceCategory


@dataclass(kw_only=True)
class PlantDto:
    id: GenericUUID
    plant_uid: str
    name: str
    city: str | None = None
    country: str | None = None
    state: str | None = None
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    creator: str | None = None
    created_at: datetime


@dataclass(kw_only=True)
class ScadaDto:
    id: GenericUUID
    name: str
    active: bool
    json_setting: str | None = None
    page: str | None = None
    path: str | None = None
    creator: str | None = None
    created_at: datetime
    plant_id: GenericUUID
    plant_name: str | None = None


@dataclass(kw_only=True)
class GatewayDto:
    id: GenericUUID
    name: str
    vendor: str | None = None
    description: str | None = None
    client_id: str
    plant_id: GenericUUID
    plant_name: str | None = None
    created_at: datetime


@dataclass(kw_only=True)
class NodeDto:
    id: GenericUUID
    name: str
    plant_id: GenericUUID
    plant_name: str | None = None
    nodes: list["NodeDto"]
    devices: list["DeviceDto"]
    creator: str | None = None


@dataclass(kw_only=True)
class DeviceDto:
    id: GenericUUID
    name: str
    device_category: DeviceCategory
    plant_id: GenericUUID
    plant_name: str | None = None
    sensor_tags: list["SensorTagDto"]
    creator: str | None = None
    updated_at: datetime


@dataclass(kw_only=True)
class SensorTagDto:
    id: GenericUUID
    name: str
    data_type: str | None = None
    topic: str
    control: bool | None = None
    plant_id: GenericUUID | None = None
    plant_name: str | None = None
    gateway_id: GenericUUID
    gateway_name: str | None = None
    created_at: datetime
    updated_at: datetime


@dataclass(kw_only=True)
class ScadaModuleItemDto:
    id: GenericUUID
    en_name: str
    zh_name: str
    image_name: str | None = None


@dataclass(kw_only=True)
class ScadaModuleDto:
    id: GenericUUID
    en_name: str
    zh_name: str
    module_items: list[ScadaModuleItemDto]


@dataclass(kw_only=True)
class DeviceUptimeDto:
    timestamp: datetime
    connected: bool


@dataclass(kw_only=True)
class DeviceStatusDto:
    id: GenericUUID
    name: str
    device_category: DeviceCategory
    plant_id: GenericUUID
    plant_name: str | None = None
    uptime: list[DeviceUptimeDto]
    updated_at: datetime

    @property
    def connected(self) -> bool:
        return any(uptime.connected for uptime in self.uptime)


@dataclass(kw_only=True)
class SensorTagRawDataDto:
    timestamp: datetime
    value: float | None
