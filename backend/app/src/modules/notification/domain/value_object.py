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


class NotifyType(IntEnum):
    ALARM = 1
    DOCUMENT = 2
    PERMISSION = 3
    WORK_ORDER = 4


class NotifyTypeMapper(StrEnum):
    ALARM = "alarm"
    DOCUMENT = "document"
    PERMISSION = "permission"


@dataclass(frozen=True)
class NotifyMessage(ValueObject, ABC):
    type: NotifyType = field(metadata={"description": "The type of the notification"})
    message: str | None = field(
        default=None, metadata={"description": "The message of the notification"}
    )


@dataclass(frozen=True)
class PermissionMessage(NotifyMessage):
    type: NotifyType = NotifyType.PERMISSION
    message: str = "Your permissions have been updated. Please log out and log in again to refresh your session."

    def __init__(self, message: str):
        super().__init__(type=NotifyType.PERMISSION)
        object.__setattr__(self, "message", message)


@dataclass(frozen=True)
class WorkOrderMessage(NotifyMessage):
    type: NotifyType = NotifyType.WORK_ORDER
    message: str = "Work order has been updated."

    def __init__(self, message: str):
        super().__init__(type=NotifyType.WORK_ORDER)
        object.__setattr__(self, "message", message)


@dataclass(kw_only=True, frozen=True)
class DownloadMessage(NotifyMessage):
    type: NotifyType = NotifyType.DOCUMENT
    access_token: str = field(metadata={"description": "The access token of the notification"})
    success: bool = field(metadata={"description": "The success of the notification"})
    filename: str | None = field(
        default=None, metadata={"description": "The filename of the notification"}
    )

    def __init__(self, access_token: str, success: bool, filename: str | None = None):
        super().__init__(type=NotifyType.DOCUMENT)
        object.__setattr__(self, "access_token", access_token)
        object.__setattr__(self, "success", success)
        object.__setattr__(self, "filename", filename)


@dataclass(kw_only=True, frozen=True)
class AlarmMessage(NotifyMessage):
    type: NotifyType = NotifyType.ALARM
    id: GenericUUID = field(metadata={"description": "The ID of the notification"})
    event_msg: str = field(metadata={"description": "The event message of the notification"})
    created_at: datetime = field(metadata={"description": "The created at of the notification"})
    plant_id: int = field(metadata={"description": "The plant ID of the notification"})
    plant_name: str = field(metadata={"description": "The plant name of the notification"})
    confirmed: datetime | None = field(
        default=None, metadata={"description": "The confirmed of the notification"}
    )

    def __init__(
        self,
        id: int,
        event_msg: str,
        created_at: datetime,
        plant_id: int,
        plant_name: str,
        confirmed: datetime | None = None,
    ):
        super().__init__(type=NotifyType.ALARM)
        object.__setattr__(self, "id", id)
        object.__setattr__(self, "event_msg", event_msg)
        object.__setattr__(self, "created_at", created_at)
        object.__setattr__(self, "plant_id", plant_id)
        object.__setattr__(self, "plant_name", plant_name)
        object.__setattr__(self, "confirmed", confirmed)
