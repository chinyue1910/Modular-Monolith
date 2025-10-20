from dataclasses import dataclass
from enum import IntEnum, StrEnum

from src.seedwork.domain.value_objects import GenericUUID, ValueObject


class RangeType(IntEnum):
    HOUR = 1
    DAY = 2
    WEEK = 3
    MONTH = 4
    YEAR = 5


class RangeTypeMapper(StrEnum):
    HOUR = "時"
    DAY = "日"
    WEEK = "周"
    MONTH = "月"
    YEAR = "年"


class MultipleType(IntEnum):
    SINGLE = 1
    MULTIPLE = 2
    COMPLEX = 3


class MultipleTypeMapper(StrEnum):
    SINGLE = "單個"
    MULTIPLE = "多個"
    COMPLEX = "單個或多個都可"


class DocumentType(IntEnum):
    RAW_DATA = 1


class DocumentTypeMapper(StrEnum):
    RAW_DATA = "RawData"


class ScadaPermission(IntEnum):
    DISABLE = 0
    READ = 1
    READWRITE = 2


class ScadaPermissionMapper(StrEnum):
    DISABLE = "無權限"
    READ = "可讀"
    READWRITE = "可讀可寫"


class NotifyType(IntEnum):
    ALARM = 1
    DOCUMENT = 2
    PERMISSION = 3


class NotifyTypeMapper(StrEnum):
    ALARM = "alarm"
    DOCUMENT = "document"
    PERMISSION = "permission"


@dataclass(kw_only=True, frozen=True)
class Module(ValueObject):
    en_name: str
    zh_name: str


@dataclass(kw_only=True, frozen=True)
class ModuleItem(ValueObject):
    en_name: str
    zh_name: str
    module: Module


@dataclass(kw_only=True)
class Permission(ValueObject):
    en_name: str
    zh_name: str
    module_item: ModuleItem


@dataclass(kw_only=True)
class Document(ValueObject):
    title: DocumentTypeMapper
    type: DocumentType
    range_type: RangeType
    multiple_type: MultipleType
    range_limit: int


@dataclass(frozen=True, kw_only=True)
class PermissionName(ValueObject):
    name: str


@dataclass(frozen=True)
class NotifyMessage:
    type: NotifyType
    message: str


@dataclass(frozen=True)
class PermissionMessage(NotifyMessage):
    type: NotifyType = NotifyType.PERMISSION
    message: str = (
        "Your permissions have been updated. Please log out and log in again to refresh your session."
    )
