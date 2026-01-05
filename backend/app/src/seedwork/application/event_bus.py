from abc import ABC, abstractmethod
from typing import TypeVar, overload

from .commands import Command
from ..domain.events import DomainEvent
from .queries import Query, PaginationQuery


TResult = TypeVar("TResult")


class EventBus(ABC):
    @abstractmethod
    async def execute_command(self, command: Command) -> None:
        raise NotImplementedError()

    @overload
    async def execute_query(self, query: Query[TResult], pagination: None = None) -> TResult: ...

    @overload
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]: ...

    @abstractmethod
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery | None = None
    ) -> TResult | tuple[int, TResult]:
        raise NotImplementedError()

    @abstractmethod
    async def publish_event(self, domain_event: DomainEvent) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def run_background_job(self, job: str, **kwargs: object) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def cancel_background_job(self, task_id: str) -> None:
        raise NotImplementedError()
