from abc import ABC, abstractmethod
from datetime import datetime
from typing import TypeVar

from src.seedwork.application.commands import Command
from src.seedwork.domain.events import DomainEvent

TResult = TypeVar("TResult")


class EventBus(ABC):
    @abstractmethod
    async def publish_event(self, domain_event: DomainEvent) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def add_background_job(
        self, job: DomainEvent | Command, eta: datetime | None = None
    ) -> None:
        raise NotImplementedError()
