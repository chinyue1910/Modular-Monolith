from enum import IntEnum, StrEnum


class AlarmLevel(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class AlarmLevelMapper(StrEnum):
    LOW = "低級告警"
    MEDIUM = "中級告警"
    HIGH = "高級告警"
