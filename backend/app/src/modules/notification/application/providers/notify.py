from abc import ABC, abstractmethod

from ...domain.value_object import NotifyMessage
from .connection import ConnectionProvider


class NotifyProvider(ABC):
    @abstractmethod
    async def connect(self, access_token: str, connection: ConnectionProvider) -> None:
        raise NotImplementedError()

    @abstractmethod
    def disconnect(self, connection: ConnectionProvider) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def send_personal_message(self, access_token: str, message: NotifyMessage) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def send_broadcast_message(self, account: str, message: NotifyMessage) -> None:
        raise NotImplementedError()
