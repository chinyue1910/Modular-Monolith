from dataclasses import dataclass, field
from enum import IntEnum, StrEnum
from ipaddress import IPv4Address
from typing import TYPE_CHECKING

from src.seedwork.domain.value_objects import ValueObject, GenericUUID

if TYPE_CHECKING:
    from .entities import Scada


class AlarmLevel(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class AlarmLevelMapper(StrEnum):
    LOW = "低級告警"
    MEDIUM = "中級告警"
    HIGH = "高級告警"


@dataclass(kw_only=True, frozen=True)
class UserProfile(ValueObject):
    name: str
    email: str
    ip: IPv4Address | None = None


@dataclass(kw_only=True, frozen=True)
class TwoFactorAuthSecret(ValueObject):
    secret: str
    type: str = "TOTP"


@dataclass(kw_only=True, frozen=True)
class RoleScope(ValueObject):
    plant_ids: list[GenericUUID] = field(default_factory=list)
    scadas: list[Scada] = field(default_factory=list, repr=False)
