from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class AuditLog(Entity):
    event_type: str = field(metadata={"description": "事件類型"})
    name: str = field(metadata={"description": "建立者姓名"})
    occurred_on: datetime = field(
        default_factory=datetime.now, metadata={"description": "事件發生時間"}
    )
    message: str | None = field(default=None, metadata={"description": "事件描述"})
