from abc import ABC, abstractmethod
from typing import TypeVar, overload

from src.seedwork.application import ApplicationModule
from src.seedwork.application.commands import Command
from src.seedwork.application.queries import Query
from src.seedwork.domain.events import DomainEvent

from ..queries import PaginationQuery

TResult = TypeVar("TResult")


class EventBusProvider(ABC, ApplicationModule):
    @abstractmethod
    async def execute_command(self, command: Command):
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
    async def publish_event(self, domain_event: DomainEvent):
        raise NotImplementedError()
