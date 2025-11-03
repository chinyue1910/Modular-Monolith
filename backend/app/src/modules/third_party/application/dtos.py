from dataclasses import dataclass
from src.seedwork.domain.value_objects import GenericUUID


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
