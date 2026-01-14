from dataclasses import dataclass, fields
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import GetCoreSchemaHandler

from .utils import serialize_value


class GenericUUID(UUID):
    @classmethod
    def next_id(cls):
        return cls(uuid4().hex)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: type, handler: GetCoreSchemaHandler):
        return handler.generate_schema(UUID)


@dataclass(kw_only=True, frozen=True)
class ValueObject:
    def serialize(self) -> dict[str, Any]:
        return {field.name: serialize_value(getattr(self, field.name)) for field in fields(self)}


@dataclass(kw_only=True, frozen=True)
class Module(ValueObject):
    en_name: str
    zh_name: str


@dataclass(kw_only=True, frozen=True)
class ModuleItem(Module):
    module: Module


@dataclass(kw_only=True, frozen=True)
class Permission(Module):
    module_item: ModuleItem


@dataclass(kw_only=True, frozen=True)
class DeviceAttributeMetaData(Module):
    unit: str


@dataclass(kw_only=True, frozen=True)
class DeviceCategory(Module):
    required_attributes: dict[str, DeviceAttributeMetaData]


class DeviceTypeEnum(StrEnum):
    power_meter = "power_meter"
    temperature_sensor = "temperature_sensor"
    other = "other"
