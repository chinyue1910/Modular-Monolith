from dataclasses import dataclass, fields
from enum import StrEnum
from typing import Any, ClassVar
from uuid import UUID, uuid4

from pydantic import GetCoreSchemaHandler

from .utils import deserialize_value, serialize_value


class GenericUUID(UUID):
    @classmethod
    def next_id(cls):
        return cls(uuid4().hex)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: type, handler: GetCoreSchemaHandler):
        return handler.generate_schema(UUID)


@dataclass(kw_only=True, frozen=True)
class ValueObject:
    _registry: ClassVar[dict[str, type["ValueObject"]]] = {}

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        cls._registry[cls.__name__] = cls

    def serialize(self) -> dict[str, Any]:
        return {field.name: serialize_value(getattr(self, field.name)) for field in fields(self)}

    @classmethod
    def deserialize(cls, type: type, data: dict[str, Any]) -> "ValueObject":
        value_object_class = cls._registry.get(type.__name__, cls)

        return value_object_class(
            **{
                field.name: deserialize_value(data[field.name], field.type)
                for field in fields(value_object_class)
            }
        )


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


@dataclass(kw_only=True, frozen=True)
class CurrentUser(ValueObject):
    id: GenericUUID
    access_token: str
