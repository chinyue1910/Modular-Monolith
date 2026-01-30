import re
from dataclasses import dataclass, field
from enum import StrEnum
from ipaddress import IPv4Address
from typing import TYPE_CHECKING

from src.seedwork.domain.value_objects import GenericUUID, ValueObject

if TYPE_CHECKING:
    from .entities import Plant, Scada


class AlarmLevel(StrEnum):
    LOW = "低級告警"
    MEDIUM = "中級告警"
    HIGH = "高級告警"


@dataclass(kw_only=True, frozen=True)
class UserProfile(ValueObject):
    name: str = field(metadata={"description": "User name"})
    email: str = field(metadata={"description": "User email"})
    ip: IPv4Address | None = field(default=None, metadata={"description": "User IP address"})

    def __post_init__(self):
        if re.fullmatch(r"[^@]+@[^@]+\.[^@]+", self.email) is None:
            raise ValueError("電子郵件格式不正確。")


@dataclass(kw_only=True, frozen=True)
class RoleScope(ValueObject):
    plants: list["Plant"] = field(default_factory=list)
    scadas: list["Scada"] = field(default_factory=list, repr=False)
    permissions: list[str] = field(default_factory=list, repr=False)

    @property
    def plant_ids(self) -> list[GenericUUID]:
        return [plant.id for plant in self.plants]

    @property
    def scada_ids(self) -> list[GenericUUID]:
        return [scada.id for scada in self.scadas]
