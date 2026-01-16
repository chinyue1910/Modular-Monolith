from abc import ABC, abstractmethod
from typing import TypeVar, overload

from ..domain.events import DomainEvent
from ..domain.value_objects import GenericUUID
from .commands import Command
from .queries import PaginationQuery, Query

TResult = TypeVar("TResult")


class EventBus(ABC):
    @overload
    async def execute(self, message: Command, pagination: None = None) -> None: ...

    @overload
    async def execute(self, message: Query[TResult], pagination: None = None) -> TResult: ...

    @overload
    async def execute(
        self, message: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]: ...

    @abstractmethod
    async def execute(
        self,
        message: Command | Query[TResult],
        pagination: PaginationQuery | None = None,
    ) -> TResult | tuple[int, TResult] | None:
        raise NotImplementedError()

    @abstractmethod
    async def run_background_job(self, **kwargs: object) -> None:
        raise NotImplementedError()
