from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import GetCoreSchemaHandler


class GenericUUID(UUID):
    @classmethod
    def next_id(cls):
        return cls(uuid4().hex)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: type, handler: GetCoreSchemaHandler):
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


@dataclass(kw_only=True, frozen=True)
class DomainEventDefaultDict(ValueObject):
    id: GenericUUID = field(metadata={"description": "事件 ID"})
    correlation_id: GenericUUID | None = field(default=None, metadata={"description": "執行 ID"})
    aggregate_id: GenericUUID = field(metadata={"description": "聚合根 ID"})
    aggregate_type: str = field(metadata={"description": "聚合根類型"})
    event_type: str = field(metadata={"description": "事件類型"})
    occurred_on: datetime = field(metadata={"description": "事件發生時間"})
    version: int = field(metadata={"description": "事件版本"})
    trigger_by_id: GenericUUID | None = field(default=None, metadata={"description": "觸發者 ID"})
