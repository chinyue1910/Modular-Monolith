from collections import defaultdict
from collections.abc import Generator, Awaitable

from typing import Callable, TypeVar

from ..domain.events import DomainEvent
from .commands import Command
from .queries import Query

TResult = TypeVar("TResult")


class ApplicationModule:
    def __init__(self, name: str = "application"):
        self.name: str = name
        self._handlers: defaultdict[
            type["Command | Query[TResult] | DomainEvent"], set[Callable[..., Awaitable[TResult]]]
        ] = defaultdict(set)
        self._sub_modules: set["ApplicationModule"] = set()

    def include_module(self, module: "ApplicationModule"):
        self._sub_modules.add(module)

    def add(self, event: type["Command | Query[TResult] | DomainEvent"]):
        def decorator(func: Callable[..., Awaitable[TResult]]):
            self._handlers[event].add(func)
            return func

        return decorator

    def iterate_handlers(
        self, message: "Command | Query[TResult] | DomainEvent"
    ) -> Generator[Callable[..., Awaitable[TResult]], None, None]:
        if type(message) in self._handlers:
            for handler in self._handlers[type(message)]:
                yield handler

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_handlers(message)
