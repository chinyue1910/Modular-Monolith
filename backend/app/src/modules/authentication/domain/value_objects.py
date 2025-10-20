from dataclasses import dataclass
from enum import IntEnum, StrEnum

from src.modules.shared.domain.value_objects import ScadaPermission
from src.seedwork.domain.value_objects import ValueObject, GenericUUID


class AlarmLevel(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class AlarmLevelMapper(StrEnum):
    LOW = "低級告警"
    MEDIUM = "中級告警"
    HIGH = "高級告警"


@dataclass(frozen=True, kw_only=True)
class ScadaAccessPermission(ValueObject):
    id: GenericUUID
    local: ScadaPermission
    remote: ScadaPermission
