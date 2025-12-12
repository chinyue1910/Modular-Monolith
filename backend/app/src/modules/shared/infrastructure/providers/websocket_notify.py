import json
from dataclasses import asdict
from typing import override

from src.modules.authentication.application.providers import TokenProvider
from src.seedwork.application.exceptions import ApplicationException

from ...application.providers import ConnectionProvider, NotifyProvider
from ...domain.value_objects import NotifyMessage


class WebSocketNotifyProvider(NotifyProvider):
    def __init__(self, token_provider: TokenProvider):
        self._active_connections: dict[str, ConnectionProvider] = {}
        self._token_provider: TokenProvider = token_provider

    @override
    async def connect(self, access_token: str, connection: ConnectionProvider):
        account = self._token_provider.decode_access_token(access_token)
        if not account:
            raise ApplicationException("無效的存取權杖", 401)

        self._active_connections[account] = connection
        await connection.accept()

    @override
    def disconnect(self, connection: ConnectionProvider):
        for account, conn in list(self._active_connections.items()):
            if conn == connection:
                del self._active_connections[account]
                break

    @override
    async def send_personal_message(self, account: str, message: NotifyMessage) -> None:
        if account in self._active_connections:
            await self._active_connections[account].send_json(json.dumps(asdict(message)))

    @override
    async def send_broadcast_message(self, message: NotifyMessage) -> None:
        for connection in self._active_connections.values():
            await connection.send_json(json.dumps(asdict(message)))
