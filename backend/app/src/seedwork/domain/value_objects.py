from uuid import UUID, uuid4
from typing import Any
from pydantic import GetCoreSchemaHandler
from dataclasses import dataclass
from enum import StrEnum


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
