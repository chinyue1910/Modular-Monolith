from collections import defaultdict
from typing import Callable, Generator

from ..domain.events import DomainEvent
from .commands import Command
from .queries import Query


class ApplicationModule:
    def __init__(self, name: str = __name__):
        self.name = name
        self._handlers: defaultdict[type["Command | Query | DomainEvent"], set[Callable]] = (
            defaultdict(set)
        )
        self._sub_modules: set[ApplicationModule] = set()

    def include_module(self, module: "ApplicationModule"):
        self._sub_modules.add(module)

    def handler(self, message: type["Command | Query | DomainEvent"]):
        def decorator(func: Callable):
            self._handlers[message].add(func)
            return func

        return decorator

    def iterate_handlers(
        self, message: "Command | Query | DomainEvent"
    ) -> Generator[Callable, None, None]:
        if type(message) in self._handlers:
            for handler in self._handlers[type(message)]:
                yield handler

        for sub_module in self._sub_modules:
            yield from sub_module.iterate_handlers(message)
