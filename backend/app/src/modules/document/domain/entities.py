from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.events import DomainEvent

from .value_objects import DocumentStatus
from .events import ExportRawDataRequestAccepted


@dataclass(kw_only=True)
class Creator(Entity):
    name: str | None = field(default=None, metadata={"description": "建立者名稱"})


@dataclass(kw_only=True)
class Document(AggregateRoot):
    name: str = field(metadata={"description": "文件名稱"})
    size: int | None = field(default=None, metadata={"description": "文件大小"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳"}
    )
    creator: Creator | None = field(default=None, metadata={"description": "建立者"})
    status: DocumentStatus = field(default=DocumentStatus.pending, metadata={"description": "狀態"})
    reason: str | None = field(default=None, metadata={"description": "失敗原因"})

    @staticmethod
    def create(name: str, event: DomainEvent, metadata: dict[str, Any]) -> "Document":
        document = Document(name=name)
        match event.event_type:
            case "ExportRawDataRequested":
                event = ExportRawDataRequestAccepted(
                    aggregate_id=document.id,
                    aggregate_type=Document.__name__,
                    event_type=ExportRawDataRequestAccepted.__name__,
                    access_token=metadata["access_token"],
                    name=name,
                    sensor_tag_ids=metadata["sensor_tag_ids"],
                    start_datetime=metadata["start_datetime"],
                    end_datetime=metadata["end_datetime"],
                    # eta=datetime.now() + timedelta(minutes=1),
                )
            case _:
                raise ValueError(f"Unknown event type: {event.event_type}")
        document.register_event(event)
        return document

    def mark_success(self, size: int) -> None:
        self.size = size
        self.status = DocumentStatus.success

    def mark_failed(self, reason: str) -> None:
        self.reason = reason
        self.status = DocumentStatus.failed
