from dataclasses import dataclass, field, asdict
from abc import ABC, abstractmethod
from typing import Self, cast, override


from .events import DomainEvent, DomainEventSource
from .mixins import BusinessRuleValidationMixin
from .value_objects import GenericUUID


@dataclass
class Entity:
    id: GenericUUID = field(default=GenericUUID.next_id(), hash=True)

    @classmethod
    def next_id(cls) -> GenericUUID:
        return GenericUUID.next_id()

    def to_dict(
        self, include: set[str] | None = None, exclude: set[str] | None = None
    ) -> dict[str, object]:
        raw = cast(dict[str, object], asdict(self))
        result: dict[str, object] = {k: v for k, v in raw.items() if not k.startswith("_")}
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


@dataclass(kw_only=True)
class EventSourced(AggregateRoot, ABC):
    _version: int = field(default=0)
    _events: list[DomainEvent | DomainEventSource] = field(default_factory=list)

    @override
    def register_event(self, event: DomainEvent | DomainEventSource):
        self._events.append(event)

    @override
    def collect_events(self) -> list[DomainEvent | DomainEventSource]:
        events = self._events[:]
        self._events.clear()
        return events

    @classmethod
    def rebuild(cls, events: list[DomainEventSource]) -> Self:
        self = object.__new__(cls)
        cls.__init__(self)
        self.load(events)
        return self

    def load(self, events: list[DomainEventSource]):
        for event in events:
            self.apply(event)
            self._version += 1

    @abstractmethod
    def apply(self, event: DomainEventSource):
        pass
