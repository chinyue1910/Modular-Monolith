from collections.abc import Iterable
from typing import Any, override

from fastapi import WebSocket

from ...application.providers import ConnectionProvider


class WebSocketConnectionProvider(ConnectionProvider):
    def __init__(self, websocket: WebSocket):
        self._websocket: WebSocket = websocket

    @override
    async def accept(
        self, subprotocol: str | None = None, headers: Iterable[tuple[bytes, bytes]] | None = None
    ) -> None:
        await self._websocket.accept(subprotocol=subprotocol, headers=headers)

    @override
    async def send_text(self, data: str) -> None:
        await self._websocket.send_text(data)

    @override
    async def send_json(self, data: Any, mode: str = "text") -> None:
        await self._websocket.send_json(data, mode=mode)

    @override
    async def receive_text(self) -> str:
        return await self._websocket.receive_text()

    @override
    async def receive_json(self, mode: str = "text") -> Any:
        return await self._websocket.receive_json(mode=mode)
