from collections import defaultdict
from collections.abc import Awaitable, Generator
from datetime import datetime
from typing import Any, Callable, TypeVar, cast, overload

from ..domain.events import DomainEvent
from ..domain.value_objects import GenericUUID
from .commands import Command
from .queries import Query

TResult = TypeVar("TResult")
TInterface = TypeVar("TInterface")


class ApplicationModule:
    def __init__(self, name: str):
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

    def iterate_message(
        self, message: str, **kwargs: object
    ) -> Generator[DomainEvent | Command, None, None]:
        handler_keys: dict[str, type[DomainEvent | Command]] = {
            job.__name__: job
            for job in (self._command_handlers | self._domain_event_handlers).keys()
        }

        for cls_name, cls in handler_keys.items():
            if cls_name != message:
                continue

            if isinstance(cls, type(Command)):
                yield cls(
                    id=GenericUUID(cast(str, kwargs["id"])),
                    trigger_by_id=GenericUUID(cast(str, kwargs["trigger_by_id"]))
                    if kwargs["trigger_by_id"]
                    else None,
                    eta=cast(datetime, kwargs["eta"]) if kwargs["eta"] else None,
                    **{
                        key: value
                        for key, value in kwargs.items()
                        if key not in ["id", "trigger_by_id", "eta"]
                    },
                )

            if isinstance(cls, type(DomainEvent)):
                yield cls(
                    id=GenericUUID(cast(str, kwargs["id"])),
                    correlation_id=GenericUUID(cast(str, kwargs["correlation_id"])),
                    aggregate_id=GenericUUID(cast(str, kwargs["aggregate_id"])),
                    aggregate_type=cast(str, kwargs["aggregate_type"]),
                    event_type=cast(str, kwargs["event_type"]),
                    occurred_on=cast(datetime, kwargs["occurred_on"]),
                    version=cast(int, kwargs["version"]),
                    trigger_by_id=GenericUUID(cast(str, kwargs["trigger_by_id"]))
                    if kwargs["trigger_by_id"]
                    else None,
                    eta=cast(datetime, kwargs["eta"]) if kwargs["eta"] else None,
                    payload=cast(dict[str, Any], kwargs["payload"]),
                    **{
                        key: value
                        for key, value in kwargs.items()
                        if key
                        not in [
                            "id",
                            "correlation_id",
                            "aggregate_id",
                            "aggregate_type",
                            "event_type",
                            "occurred_on",
                            "version",
                            "trigger_by_id",
                            "eta",
                            "payload",
                        ]
                    },
                )

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_message(message, **kwargs)

    @overload
    def iterate_handlers(
        self, message: Command
    ) -> Generator[Callable[..., Awaitable[None]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: Query[TResult]
    ) -> Generator[Callable[..., Awaitable[Any]], None, None]: ...

    @overload
    def iterate_handlers(
        self, message: DomainEvent
    ) -> Generator[Callable[..., Awaitable[None]], None, None]: ...

    def iterate_handlers(
        self, message: Command | Query[TResult] | DomainEvent
    ) -> Generator[
        Callable[..., Awaitable[None]] | Callable[..., Awaitable[Any]],
        None,
        None,
    ]:
        if isinstance(message, Command) and type(message) in self._command_handlers:
            yield from self._command_handlers[type(message)]

        if isinstance(message, Query) and type(message) in self._query_handlers:
            yield from self._query_handlers[type(message)]

        if isinstance(message, DomainEvent) and type(message) in self._domain_event_handlers:
            yield from self._domain_event_handlers[type(message)]

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_handlers(message)
