from dataclasses import dataclass, field, asdict

from .events import DomainEvent
from .mixins import BusinessRuleValidationMixin
from .value_objects import GenericUUID


@dataclass
class Entity:
    id: GenericUUID = field(default=GenericUUID.next_id(), hash=True)

    @classmethod
    def next_id(cls) -> GenericUUID:
        return GenericUUID.next_id()

    def to_dict(self, include: set[str] | None = None, exclude: set[str] | None = None) -> dict:
        result = {k: v for k, v in asdict(self).items() if not k.startswith("_")}
        if include:
            result = {k: v for k, v in result.items() if k in include}
        if exclude:
            result = {k: v for k, v in result.items() if k not in exclude}
        return result


@dataclass(kw_only=True)
class AggregateRoot(BusinessRuleValidationMixin, Entity):
    _events: list[DomainEvent] = field(default_factory=list)

    def register_event(self, event: DomainEvent):
        self._events.append(event)

    def collect_events(self) -> list[DomainEvent]:
        events = self._events[:]
        self._events.clear()
        return events
