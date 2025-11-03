from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Read


from src.seedwork.domain.value_objects import GenericUUID, ValueObject


@dataclass(frozen=True)
class Credentials(ValueObject):
    channel_id: str
    channel_name: str
    channel_secret: str
    channel_access_token: str


class Action(StrEnum):
    ToggleRichMenu = "/切換選單"
    Introduction = "使用說明"
    MemberBinding = "會員綁定"
    MaintainOverview = "我要查看維護總覽"
    WorkOrderList = "我要查看今日工單"
    AlarmList = "我要查看今日告警"
    PowerConsumption = "我要查看今日用電"
    PowerGeneration = "我要查看今日發電"


@dataclass(frozen=True)
class WebhookMessageEvent(ValueObject):
    user_id: str
    action: Action


@dataclass(frozen=True)
class WebhookPostbackEvent(ValueObject):
    user_id: str
    action: Action
    reply_token: str


@dataclass(frozen=True)
class WebhookFollowEvent(ValueObject):
    user_id: str    


@dataclass(frozen=True)
class WebhookAccountLinkEvent(ValueObject):
    user_id: str    
    success: bool
    nonce: str


@dataclass(frozen=True)
class PostBackData(ValueObject):
    action: Action
    plant_id: GenericUUID | None = None


class RichMenuType(IntEnum):
    DEFAULT = 1
    MEMBER = 2
