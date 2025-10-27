from abc import ABC, abstractmethod
from typing import TypeVar, overload

from src.seedwork.application.commands import Command
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.events import DomainEvent

TResult = TypeVar("TResult")

class EventBus(ABC):
    @abstractmethod
    async def execute_command(self, command: Command):
        raise NotImplementedError()

    @overload
    async def execute_query(self, query: Query[TResult], pagination: None = None) -> TResult:
        raise NotImplementedError()

    @overload
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]:
        raise NotImplementedError()

    @abstractmethod
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery | None = None
    ) -> TResult | tuple[int, TResult]:
        raise NotImplementedError()

    @abstractmethod
    async def publish_event(self, domain_event: DomainEvent):
        raise NotImplementedError()
