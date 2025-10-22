from dataclasses import dataclass
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class ScadaDto:
    id: GenericUUID
    name: str
    active: bool
    json_setting: str | None = None
    page: str | None = None
    path: str | None = None
    created_at: datetime
