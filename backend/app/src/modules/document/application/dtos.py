from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID

from ..domain.value_objects import DocumentStatus


@dataclass(kw_only=True)
class DocumentDto:
    id: GenericUUID
    name: str
    size: int | None = field(default=None)
    created_at: datetime
    updated_at: datetime
    creator: str | None = field(default=None)
    status: DocumentStatus = field(default=DocumentStatus.pending)
