from dataclasses import dataclass, field

from .events import DomainEvent
from .mixins import BusinessRuleValidationMixin
from .value_objects import GenericUUID


@dataclass
class Entity:
    id: GenericUUID = field(hash=True)

    @classmethod
    def next_id(cls) -> GenericUUID:
        return GenericUUID.next_id()


@dataclass(kw_only=True)
class AggregateRoot(BusinessRuleValidationMixin, Entity):
    events: list[DomainEvent] = field(default_factory=list)

    def register_event(self, event: DomainEvent):
        self.events.append(event)

    def collect_events(self) -> list[DomainEvent]:
        events = self.events[:]
        self.events.clear()
        return events
