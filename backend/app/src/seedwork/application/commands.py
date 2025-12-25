from dataclasses import dataclass, field
from uuid import UUID, uuid4

from ..domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class Command:
    id: UUID = field(default_factory=uuid4)
    trigger_by_id: GenericUUID | None = field(default=None, metadata={"description": "觸發者 ID"})
