from dataclasses import dataclass

from src.seedwork.domain.events import DomainEvent

from .value_objects import RoleScope


@dataclass
class UserCreatedEvent(DomainEvent): ...


@dataclass
class RoleUpdatedEvent(DomainEvent):
    original_active: bool
    original_scope: RoleScope


@dataclass
class RoleDeletedEvent(DomainEvent): ...


@dataclass
class UserPermissionChangedEvent(DomainEvent):
    message: str
