from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class PlantCreatedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class PlantDeletedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class ScadaCreatedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class ExportRawDataRequested(DomainEvent):
    access_token: str = field(metadata={"description": "存取token"})
    name: str = field(metadata={"description": "檔案名稱"})
    sensor_tag_ids: list[GenericUUID] = field(metadata={"description": "感測器ID"})
    start_datetime: datetime = field(metadata={"description": "開始時間"})
    end_datetime: datetime = field(metadata={"description": "結束時間"})


@dataclass(kw_only=True)
class ExportRawDataCompleted(DomainEvent):
    access_token: str = field(metadata={"description": "存取token"})
    name: str = field(metadata={"description": "檔案名稱"})
    size: int = field(metadata={"description": "檔案大小"})


@dataclass(kw_only=True)
class ExportRawDataFailed(DomainEvent):
    access_token: str = field(metadata={"description": "存取token"})
    name: str = field(metadata={"description": "檔案名稱"})
    reason: str = field(metadata={"description": "失敗原因"})
