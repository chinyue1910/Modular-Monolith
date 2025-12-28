from collections import defaultdict
from collections.abc import Awaitable, Generator
from typing import Any, Callable, TypeVar, overload
from datetime import datetime

from ..domain.events import DomainEvent
from ..domain.value_objects import GenericUUID
from .commands import Command
from .queries import Query

TResult = TypeVar("TResult")
TInterface = TypeVar("TInterface")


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
        self._injectables: dict[type[Any], Callable[..., Awaitable[Any]]] = {}

    def include_module(self, module: "ApplicationModule"):
        self._sub_modules.add(module)

    def injectable(self, interface: type[TInterface]):
        def decorator(func: Callable[..., Awaitable[TInterface]]):
            self._injectables[interface] = func
            return func

        return decorator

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
        self, message: Command, **kwargs: object
    ) -> Generator[tuple[Command, Callable[..., Awaitable[None]]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: Query[TResult], **kwargs: object
    ) -> Generator[tuple[Query[TResult], Callable[..., Awaitable[Any]]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: DomainEvent, **kwargs: object
    ) -> Generator[tuple[DomainEvent, Callable[..., Awaitable[None]]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: str, **kwargs: object
    ) -> Generator[tuple[DomainEvent | Command, Callable[..., Awaitable[None]]], None, None]: ...

    def iterate_handlers(
        self, message: Command | Query[TResult] | DomainEvent | str, **kwargs: object
    ) -> Generator[
        tuple[Command, Callable[..., Awaitable[None]]]
        | tuple[Query[TResult], Callable[..., Awaitable[Any]]]
        | tuple[DomainEvent, Callable[..., Awaitable[None]]]
        | tuple[DomainEvent | Command, Callable[..., Awaitable[None]]],
        None,
        None,
    ]:
        if isinstance(message, Command) and type(message) in self._command_handlers:
            for handler in self._command_handlers[type(message)]:
                yield (message, handler)

        if isinstance(message, Query) and type(message) in self._query_handlers:
            for handler in self._query_handlers[type(message)]:
                yield (message, handler)

        if isinstance(message, DomainEvent) and type(message) in self._domain_event_handlers:
            for handler in self._domain_event_handlers[type(message)]:
                yield (message, handler)

        if isinstance(message, str):
            mapping: dict[str, type[DomainEvent | Command]] = {
                message.__name__: message
                for message in (self._command_handlers | self._domain_event_handlers).keys()
            }
            cls = mapping[message]
            instance: Command | DomainEvent
            if isinstance(cls, type(Command)):
                instance = cls(
                    id=GenericUUID(str(kwargs["id"])),
                    trigger_by_id=GenericUUID(str(kwargs["trigger_by_id"])),
                    **kwargs,
                )

                for handler in self._command_handlers[cls]:
                    yield (instance, handler)

            if isinstance(cls, type(DomainEvent)):
                instance = cls(
                    id=GenericUUID(str(kwargs["id"])),
                    correlation_id=GenericUUID(str(kwargs["correlation_id"])),
                    aggregate_id=GenericUUID(str(kwargs["aggregate_id"])),
                    aggregate_type=str(kwargs["aggregate_type"]),
                    event_type=str(kwargs["event_type"]),
                    occurred_on=datetime.fromisoformat(str(kwargs["occurred_on"])),
                    version=int(str(kwargs["version"])),
                    trigger_by_id=GenericUUID(str(kwargs["trigger_by_id"])),
                    payload=kwargs["payload"],
                )
                for handler in self._domain_event_handlers[cls]:
                    yield (instance, handler)

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_handlers(message)
