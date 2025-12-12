from collections import defaultdict
from collections.abc import Generator, Awaitable
from types import NoneType
from typing import Callable

from ..domain.events import DomainEvent
from .commands import Command
from .queries import Query


class ApplicationModule:
    name: str
    _handlers: defaultdict[
        type["Command | Query[NoneType] | DomainEvent"], set[Callable[..., Awaitable[object]]]
    ] = defaultdict(set)
    _sub_modules: set["ApplicationModule"] = set()

    def __init__(self, name: str = "application"):
        self.name = name

    def include_module(self, module: "ApplicationModule"):
        self._sub_modules.add(module)

    def add(self, event: type["Command | Query[NoneType] | DomainEvent"]):
        def decorator(func: Callable[..., Awaitable[object]]):
            self._handlers[event].add(func)
            return func

        return decorator

    def iterate_handlers(
        self, message: "Command | Query[NoneType] | DomainEvent"
    ) -> Generator[Callable[..., Awaitable[object]], None, None]:
        if type(message) in self._handlers:
            for handler in self._handlers[type(message)]:
                yield handler

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_handlers(message)
