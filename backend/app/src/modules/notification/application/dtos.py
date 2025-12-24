from dataclasses import dataclass
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID

from ..domain.value_object import RichMenuType


@dataclass(kw_only=True)
class PlantDTO:
    id: GenericUUID
    name: str


@dataclass(kw_only=True)
class RichMenuDTO:
    id: GenericUUID
    rich_menu_id: str
    rich_menu_setting: str
    image: str | None
    rich_menu_type: RichMenuType | None


@dataclass(kw_only=True)
class LineBotDTO:
    id: GenericUUID
    channel_id: str
    channel_name: str
    channel_secret: str
    channel_access_token: str
    plants: list[PlantDTO]
    rich_menus: list[RichMenuDTO]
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
