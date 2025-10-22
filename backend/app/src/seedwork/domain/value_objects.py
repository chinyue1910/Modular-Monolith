from uuid import UUID, uuid4
from typing import Any
from pydantic import GetCoreSchemaHandler
from dataclasses import dataclass
from enum import IntEnum, StrEnum


class GenericUUID(UUID):
    def __eq__(self, other):
        return type(self) is type(other) and super().__eq__(other)

    def __hash__(self):
        return hash((type(self), super().__hash__()))

    @classmethod
    def next_id(cls):
        return cls(int=uuid4().int)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler: GetCoreSchemaHandler):
        return handler.generate_schema(UUID)


class ValueObject: ...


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


@dataclass(kw_only=True)
class Document(ValueObject):
    title: DocumentTypeMapper
    type: DocumentType
    range_type: RangeType
    multiple_type: MultipleType
    range_limit: int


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
