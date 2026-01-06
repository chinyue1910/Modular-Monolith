from dataclasses import dataclass

from src.seedwork.domain.events import DomainEvent


@dataclass(kw_only=True)
class PlantCreatedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class PlantDeletedEvent(DomainEvent): ...


@dataclass(kw_only=True)
class MinDataAppendedEvent(DomainEvent): ...
