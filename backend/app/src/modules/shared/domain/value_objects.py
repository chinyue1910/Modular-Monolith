from dataclasses import dataclass, field
from datetime import datetime
from typing import BinaryIO

from src.seedwork.domain.value_objects import ValueObject


@dataclass(frozen=True)
class FileObject(ValueObject):
    filename: str
    content_type: str
    size: int
    stream: BinaryIO

    def to_bytes(self) -> bytes:
        _ = self.stream.seek(0)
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
