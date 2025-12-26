from collections.abc import Generator, Awaitable
from collections import defaultdict

from typing import Any, Callable, TypeVar, overload

from ..domain.events import DomainEvent
from .commands import Command
from .queries import Query

TResult = TypeVar("TResult")


class ApplicationModule:
    def __init__(self, name: str = "application"):
        self.name: str = name
        self._command_handlers: dict[
            type[Command],
            set[Callable[..., Awaitable[None]]],
        ] = defaultdict(set)
        self._domain_event_handlers: dict[
            type[DomainEvent],
            set[Callable[..., Awaitable[None]]],
        ] = defaultdict(set)
        self._query_handlers: dict[
            type[Query[Any]],
            set[Callable[..., Awaitable[Any | tuple[int, Any]]] | Callable[..., Awaitable[Any]]],
        ] = defaultdict(set)
        self._sub_modules: set["ApplicationModule"] = set()

    def include_module(self, module: "ApplicationModule"):
        self._sub_modules.add(module)

    def add_command_handler(self, command: type[Command]):
        def decorator(
            func: Callable[..., Awaitable[None]],
        ):
            self._command_handlers[command].add(func)
            return func

        return decorator

    def add_query_handler(self, query: type[Query[TResult]]):
        def decorator(
            func: Callable[..., Awaitable[TResult | tuple[int, TResult]]]
            | Callable[..., Awaitable[TResult]],
        ):
            self._query_handlers[query].add(func)
            return func

        return decorator

    def add_domain_event_handler(self, event: type[DomainEvent]):
        def decorator(
            func: Callable[..., Awaitable[None]],
        ):
            self._domain_event_handlers[event].add(func)
            return func

        return decorator

    @overload
    def iterate_handlers(
        self, message: Command
    ) -> Generator[tuple[Command, set[Callable[..., Awaitable[None]]]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: Query[TResult]
    ) -> Generator[tuple[Query[TResult], set[Callable[..., Awaitable[Any]]]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: DomainEvent
    ) -> Generator[tuple[DomainEvent, set[Callable[..., Awaitable[None]]]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: str
    ) -> Generator[
        tuple[DomainEvent | Command, set[Callable[..., Awaitable[None]]]], None, None
    ]: ...

    def iterate_handlers(
        self, message: Command | Query[TResult] | DomainEvent | str
    ) -> Generator[
        tuple[Command, set[Callable[..., Awaitable[None]]]]
        | tuple[Query[TResult], set[Callable[..., Awaitable[Any]]]]
        | tuple[DomainEvent, set[Callable[..., Awaitable[None]]]]
        | tuple[DomainEvent | Command, set[Callable[..., Awaitable[None]]]],
        None,
        None,
    ]:
        if isinstance(message, Command) and type(message) in self._command_handlers:
            yield (message, self._command_handlers[type(message)])

        if isinstance(message, Query) and type(message) in self._query_handlers:
            yield (message, self._query_handlers[type(message)])

        if isinstance(message, DomainEvent) and type(message) in self._domain_event_handlers:
            yield (message, self._domain_event_handlers[type(message)])

        if isinstance(message, str):
            mapping: dict[str, type[DomainEvent | Command]] = {
                message.__name__: message
                for message in (self._command_handlers | self._domain_event_handlers).keys()
            }
            yield (
                mapping[message],
                (self._domain_event_handlers | self._command_handlers)[mapping[message]],
            )

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_handlers(message)
