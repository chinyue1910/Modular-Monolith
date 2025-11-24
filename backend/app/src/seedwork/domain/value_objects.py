from uuid import UUID, uuid4
from typing import Any
from pydantic import GetCoreSchemaHandler
from dataclasses import dataclass


class GenericUUID(UUID):
    @classmethod
    def next_id(cls):
        return cls(uuid4().hex)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler: GetCoreSchemaHandler):
        return handler.generate_schema(UUID)


class ValueObject: ...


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
class DeviceAttributeMetaData(ValueObject):
    en_name: str
    zh_name: str
    unit: str


@dataclass(kw_only=True)
class DeviceCategory(ValueObject):
    en_name: str
    zh_name: str
    required_attributes: dict[str, DeviceAttributeMetaData]
