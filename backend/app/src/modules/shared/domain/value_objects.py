from dataclasses import dataclass, field
from enum import IntEnum, StrEnum
from datetime import datetime
from typing import BinaryIO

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
    message: str | None = None


@dataclass(frozen=True)
class PermissionMessage(NotifyMessage):
    type: NotifyType = NotifyType.PERMISSION
    message: str = (
        "Your permissions have been updated. Please log out and log in again to refresh your session."
    )


@dataclass(frozen=True, kw_only=True)
class DownloadMessage(NotifyMessage):
    type: NotifyType = NotifyType.DOCUMENT
    access_token: str
    success: bool
    filename: str | None = None


@dataclass(frozen=True, kw_only=True)
class AlarmMessage(NotifyMessage):
    type: NotifyType = NotifyType.ALARM
    id: int
    # severe_degree: alarm_schema.SevereDegree
    event_msg: str
    created_at: datetime
    plant_id: int
    plant_name: str
    confirmed: datetime | None = None


@dataclass(frozen=True)
class FileObject(ValueObject):
    filename: str
    content_type: str
    size: int
    stream: BinaryIO

    def to_bytes(self) -> bytes:
        self.stream.seek(0)
        return self.stream.read()

    def __post_init__(self):
        if self.size > 2 * 1024 * 1024:
            raise ValueError("File size exceeds the maximum limit of 2MB")


@dataclass(kw_only=True, frozen=True)
class TwoFactorAuthSecret(ValueObject):
    secret: str
    type: str = "TOTP"


@dataclass(frozen=True)
class TimestampMetaData(ValueObject):
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass(frozen=True)
class Money(ValueObject):
    amount: float
    currency: str = "TWD"

    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("Amount must be non-negative")
