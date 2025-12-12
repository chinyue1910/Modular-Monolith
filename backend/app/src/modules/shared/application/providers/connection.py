from collections.abc import Iterable
from typing import Any, Protocol


class ConnectionProvider(Protocol):
    async def accept(
        self, subprotocol: str | None = None, headers: Iterable[tuple[bytes, bytes]] | None = None
    ) -> None:
        raise NotImplementedError()

    async def send_text(self, data: str) -> None:
        raise NotImplementedError()

    async def send_json(self, data: Any, mode: str = "text") -> None:
        raise NotImplementedError()

    async def receive_text(self) -> str:
        raise NotImplementedError()

    async def receive_json(self, mode: str = "text") -> Any:
        raise NotImplementedError()
