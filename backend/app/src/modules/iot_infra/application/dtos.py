from dataclasses import dataclass
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class PlantDto:
    id: GenericUUID
    name: str
    city: str | None = None
    country: str | None = None
    state: str | None = None
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    created_at: datetime | None = None
    creator: str | None = None


@dataclass(kw_only=True)
class ScadaDto:
    id: GenericUUID
    name: str
    active: bool
    json_setting: str | None = None
    page: str | None = None
    path: str | None = None
    created_at: datetime
