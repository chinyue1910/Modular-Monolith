from abc import ABC, abstractmethod
from typing import Set

from src.seedwork.application.providers import SingletonABCMeta


class CacheProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    def get(self, key: str) -> str | None:
        raise NotImplementedError()

    @abstractmethod
    def set(self, key: str, value: str, expire: int = 0) -> None:
        raise NotImplementedError()

    @abstractmethod
    def ttl(self, key: str) -> int:
        raise NotImplementedError()

    @abstractmethod
    def get_set(self, key: str) -> Set[str]:
        raise NotImplementedError()

    @abstractmethod
    def add_to_set(self, key: str, *values: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    def expire(self, key: str, expire: int) -> None:
        raise NotImplementedError()

    @abstractmethod
    def delete(self, key: str) -> None:
        raise NotImplementedError()
