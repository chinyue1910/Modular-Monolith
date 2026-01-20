from collections import defaultdict
from collections.abc import Awaitable, AsyncGenerator, Generator
from typing import Any, Callable, TypeVar, overload

from ..domain.events import DomainEvent
from .commands import Command
from .queries import Query

TResult = TypeVar("TResult")
TInterface = TypeVar("TInterface")


class ApplicationModule:
    def __init__(self, name: str):
        self.name: str = name
        self._handlers: dict[
            type[Command | DomainEvent | Query[Any]],
            set[Callable[..., Awaitable[None]]],
        ] = defaultdict(set)
        self._sub_modules: set["ApplicationModule"] = set()
        self._dependencies: dict[
            type[Any], Callable[..., Awaitable[Any] | AsyncGenerator[Any, None]]
        ] = {}

    def include_module(self, module: "ApplicationModule"):
        self._sub_modules.add(module)

    def register_dependency(self, interface: type[TInterface]):
        def decorator(
            func: Callable[..., Awaitable[TInterface] | AsyncGenerator[TInterface, None]],
        ):
            self._dependencies[interface] = func
            return func

        return decorator

    def register_handler(self, message_type: type[Command | DomainEvent | Query[TResult]]):
        def decorator(
            func: Callable[..., Awaitable[None] | Awaitable[Any]],
        ):
            self._handlers[message_type].add(func)
            return func

        return decorator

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
        if type(message) in self._handlers:
            yield from self._handlers[type(message)]

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_handlers(message)
