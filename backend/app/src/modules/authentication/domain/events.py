from dataclasses import dataclass, field

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass
class UserCreatedEvent(DomainEvent):
    email: str
    two_factor: str


@dataclass
class RoleUpdatedEvent(DomainEvent):
    user_id: GenericUUID


@dataclass
class RoleDeletedEvent(DomainEvent):
    user_id: GenericUUID


@dataclass
class PermissionChangedEvent(DomainEvent):
    user_id: GenericUUID
