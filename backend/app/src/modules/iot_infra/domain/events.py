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
    name: str = field(default="感測器原始資料", metadata={"description": "檔案名稱"})
    sensor_tag_ids: list[GenericUUID] = field(metadata={"description": "感測器ID"})
    start_datetime: datetime = field(metadata={"description": "開始時間"})
    end_datetime: datetime = field(metadata={"description": "結束時間"})
