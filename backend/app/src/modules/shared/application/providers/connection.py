from abc import ABC, abstractmethod
from typing import Iterable, Any


class ConnectionProvider(ABC):
    @abstractmethod
    async def accept(
        self, subprotocol: str | None = None, headers: Iterable[tuple[bytes, bytes]] | None = None
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def send_text(self, data: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def send_json(self, data: Any, mode: str = "text") -> None:
        raise NotImplementedError()

    @abstractmethod
    async def receive_text(self) -> str:
        raise NotImplementedError()

    @abstractmethod
    async def receive_json(self, mode: str = "text") -> Any:
        raise NotImplementedError()
