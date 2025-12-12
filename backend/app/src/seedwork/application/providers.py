from abc import ABCMeta
from typing import override


class SingletonMeta(type):
    _instances: dict["SingletonMeta", object] = {}

    @override
    def __call__(cls, *args: object, **kwargs: object) -> object:
        if cls not in cls._instances:
            cls._instances[cls] = super(SingletonMeta, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


class SingletonABCMeta(SingletonMeta, ABCMeta): ...
