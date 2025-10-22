from enum import IntEnum, StrEnum


class ScadaPermission(IntEnum):
    DISABLE = 0
    READ = 1
    READWRITE = 2


class ScadaPermissionMapper(StrEnum):
    DISABLE = "無權限"
    READ = "可讀"
    READWRITE = "可讀可寫"
