import json
from dataclasses import asdict

from src.modules.shared.application.providers import TokenProvider
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...application.providers import ConnectionProvider, NotifyProvider
from ...domain.repositories import UserRepository
from ...domain.value_objects import NotifyMessage


class WebSocketNotifyProvider(NotifyProvider):
    def __init__(self, token_provider: TokenProvider, user_repository: UserRepository):
        self._active_connections: dict[GenericUUID, ConnectionProvider] = {}
        self._token_provider = token_provider
        self._user_repository = user_repository

    async def connect(self, access_token: str, connection: ConnectionProvider):
        account = self._token_provider.decode_access_token(access_token)
        if not account:
            raise ApplicationException(message="無效的存取權杖", status_code=401)

        user = await self._user_repository.get_by_account(account=account)
        if user is None:
            raise ApplicationException(message="無效的使用者", status_code=401)

        self._active_connections[user.id] = connection
        await connection.accept()

    def disconnect(self, connection: ConnectionProvider):
        for user_id, conn in list(self._active_connections.items()):
            if conn == connection:
                del self._active_connections[user_id]
                break

    async def send_personal_message(self, user_id: GenericUUID, message: NotifyMessage) -> None:
        await self._active_connections[user_id].send_json(json.dumps(asdict(message)))

    async def send_broadcast_message(self, message: NotifyMessage) -> None:
        for connection in self._active_connections.values():
            await connection.send_json(json.dumps(asdict(message)))
