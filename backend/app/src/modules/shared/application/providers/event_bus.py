from abc import ABC, abstractmethod
from typing import TypeVar

from src.seedwork.domain.events import DomainEvent

TResult = TypeVar("TResult")


class EventBus(ABC):
    @abstractmethod
    async def publish_event(self, domain_event: DomainEvent) -> None:
        raise NotImplementedError()
