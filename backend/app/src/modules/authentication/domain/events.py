from dataclasses import dataclass, field

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID


@dataclass
class UserCreatedEvent(DomainEvent):
    email: str
    two_factor: str


@dataclass
class PermissionChangedEvent(DomainEvent):
    user_id: GenericUUID


@dataclass
class UserHierarchyPermissionsUpdatedEvent(DomainEvent):
    user_id: GenericUUID


@dataclass(kw_only=True)
class UserDeletedEvent(DomainEvent):
    user_ids: list[GenericUUID] = field(default_factory=list)
    role_ids: list[GenericUUID] = field(default_factory=list)
    original_created_by_id: GenericUUID
    new_created_by_id: GenericUUID


@dataclass
class UserDeleteFailedEvent(UserDeletedEvent): ...
