import json
from dataclasses import asdict
from typing import Any, override
from collections import defaultdict

from src.modules.authentication.application.providers import TokenProvider
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...application.providers import ConnectionProvider, NotifyProvider
from ...domain.value_object import NotifyMessage


def _dict_factory(obj: list[tuple[str, Any]]) -> dict[str, Any]:
    return {k: str(v) if isinstance(v, GenericUUID) else v for k, v in obj if v is not None}


class WebSocketNotifyProvider(NotifyProvider):
    def __init__(self, token_provider: TokenProvider):
        self._active_connections: defaultdict[str, dict[str, ConnectionProvider]] = defaultdict(
            dict
        )
        self._token_provider: TokenProvider = token_provider

    @property
    def personal_connections(self) -> dict[str, ConnectionProvider]:
        return {
            access_token: connection
            for active_connections in self._active_connections.values()
            for access_token, connection in active_connections.items()
        }

    @override
    async def connect(self, access_token: str, connection: ConnectionProvider):
        account = self._token_provider.decode_access_token(access_token)
        if not account:
            raise ApplicationException("無效的存取權杖", 401)

        self._active_connections[account][access_token] = connection
        await connection.accept()

    @override
    def disconnect(self, connection: ConnectionProvider):
        for account, active_connections in self._active_connections.items():
            for access_token, conn in active_connections.items():
                if connection == conn:
                    del self._active_connections[account][access_token]
                    break

    @override
    async def send_personal_message(self, access_token: str, message: NotifyMessage) -> None:
        if access_token in self.personal_connections:
            await self.personal_connections[access_token].send_json(
                json.dumps(asdict(message, dict_factory=_dict_factory))
            )

    @override
    async def send_broadcast_message(self, account: str, message: NotifyMessage) -> None:
        if account in self._active_connections:
            for connection in self._active_connections[account].values():
                await connection.send_json(json.dumps(asdict(message, dict_factory=_dict_factory)))
