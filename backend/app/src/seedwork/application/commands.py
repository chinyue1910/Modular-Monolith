from dataclasses import dataclass, field
from datetime import datetime

from ..domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class Command:
    id: GenericUUID = field(default_factory=GenericUUID.next_id)
    trigger_by_id: GenericUUID | None = field(default=None, metadata={"description": "觸發者 ID"})
    eta: datetime | None = field(default=None, metadata={"description": "事件觸發時間"})
