from dataclasses import dataclass, field
from enum import IntEnum, StrEnum
from datetime import datetime

from src.seedwork.domain.value_objects import ValueObject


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
    message: str


@dataclass(frozen=True)
class PermissionMessage(NotifyMessage):
    type: NotifyType = NotifyType.PERMISSION
    message: str = (
        "Your permissions have been updated. Please log out and log in again to refresh your session."
    )


@dataclass(frozen=True)
class TimestampMetaData(ValueObject):
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
