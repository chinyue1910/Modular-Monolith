from dataclasses import dataclass

from src.seedwork.domain.events import DomainEvent


@dataclass
class UserCreatedEvent(DomainEvent): ...


@dataclass
class RoleUpdatedEvent(DomainEvent): ...


@dataclass
class RoleDeletedEvent(DomainEvent): ...


@dataclass
class UserPermissionChangedEvent(DomainEvent):
    message: str
