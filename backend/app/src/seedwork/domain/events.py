from uuid import UUID, uuid4
from dataclasses import dataclass, field


@dataclass(kw_only=True)
class DomainEvent:
    id: UUID = field(default_factory=uuid4)
