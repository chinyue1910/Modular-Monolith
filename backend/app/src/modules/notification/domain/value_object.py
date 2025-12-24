from dataclasses import dataclass, field
from enum import IntEnum, StrEnum


from src.seedwork.domain.value_objects import ValueObject


@dataclass(frozen=True)
class Credentials(ValueObject):
    channel_id: str = field(metadata={"description": "The channel ID"})
    channel_name: str = field(metadata={"description": "The channel name"})
    channel_secret: str = field(metadata={"description": "The channel secret"})
    channel_access_token: str = field(metadata={"description": "The channel access token"})


class Action(StrEnum):
    ToggleRichMenu = "/切換選單"
    Introduction = "使用說明"
    MemberBinding = "會員綁定"
    MaintenanceOverview = "我要查看維護總覽"
    WorkOrderList = "我要查看今日工單"
    AlarmList = "我要查看今日告警"
    PowerConsumption = "我要查看今日用電"
    PowerGeneration = "我要查看今日發電"


class RichMenuType(IntEnum):
    DEFAULT = 1
    MEMBER = 2


class NotifyType(IntEnum):
    ALARM = 1
    DOCUMENT = 2
    PERMISSION = 3


class NotifyTypeMapper(StrEnum):
    ALARM = "alarm"
    DOCUMENT = "document"
    PERMISSION = "permission"


@dataclass(frozen=True)
class NotifyMessage(ValueObject):
    type: NotifyType
    message: str | None = None
