from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot, Entity

from .value_objects import DocumentStatus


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

    @staticmethod
    def create(name: str) -> "Document":
        return Document(name=name)
