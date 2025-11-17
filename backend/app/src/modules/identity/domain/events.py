from dataclasses import dataclass, field

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass
class UserCreatedEvent(DomainEvent):
    email: str = field(metadata={"description": "The email of the created user"})
    two_factor: str = field(metadata={"description": "The two-factor authentication secret"})


@dataclass
class RoleUpdatedEvent(DomainEvent):
    user_id: GenericUUID = field(metadata={"description": "The ID of the user who had the role"})


@dataclass
class RoleDeletedEvent(DomainEvent):
    user_id: GenericUUID = field(metadata={"description": "The ID of the user who had the role"})
