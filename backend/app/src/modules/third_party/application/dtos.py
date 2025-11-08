from dataclasses import dataclass
from src.seedwork.domain.value_objects import GenericUUID
from datetime import datetime


@dataclass(kw_only=True)
class LineBotDTO:
    id: GenericUUID
    channel_id: str
    channel_name: str
    channel_secret: str
    channel_access_token: str
    plant_names: list[str]
    verified_at: str | None
    creator: str | None


@dataclass(kw_only=True)
class LineAccountDTO:
    id: GenericUUID
    line_id: str
    name: str
    active: bool
    remark: str | None
    created_at: datetime | None
