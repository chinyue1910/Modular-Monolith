from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum, StrEnum

from src.seedwork.domain.value_objects import GenericUUID, ValueObject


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


class NotifyType(StrEnum):
    alarm = "alarm"
    document = "document"
    permission = "permission"
    work_order = "work_order"


@dataclass(frozen=True)
class NotifyMessage(ValueObject, ABC):
    type: NotifyType = field(metadata={"description": "The type of the notification"})
    message: str | None = field(
        default=None, metadata={"description": "The message of the notification"}
    )


@dataclass(frozen=True)
class PermissionMessage(NotifyMessage):
    type: NotifyType = field(default=NotifyType.permission, init=False)
    message: str = "Your permissions have been updated. Please log out and log in again to refresh your session."


@dataclass(frozen=True)
class WorkOrderMessage(NotifyMessage):
    type: NotifyType = field(default=NotifyType.work_order, init=False)
    message: str = "Work order has been updated."


@dataclass(kw_only=True, frozen=True)
class DownloadMessage(NotifyMessage):
    type: NotifyType = field(default=NotifyType.document, init=False)
    document_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the document"}
    )
    reason: str | None = field(default=None, metadata={"description": "錯誤訊息"})


@dataclass(kw_only=True, frozen=True)
class AlarmMessage(NotifyMessage):
    type: NotifyType = field(default=NotifyType.alarm, init=False)
    id: GenericUUID = field(metadata={"description": "The ID of the notification"})
    event_msg: str = field(metadata={"description": "The event message of the notification"})
    created_at: datetime = field(metadata={"description": "The created at of the notification"})
    plant_name: str | None = field(metadata={"description": "The plant name of the notification"})
    confirmed: datetime | None = field(
        default=None, metadata={"description": "The confirmed of the notification"}
    )
