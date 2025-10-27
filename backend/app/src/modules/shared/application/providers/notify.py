from abc import ABC, abstractmethod

from src.seedwork.application.providers import SingletonABCMeta
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.value_objects import NotifyMessage
from .connection import ConnectionProvider


class NotifyProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    async def connect(self, access_token: str, connection: ConnectionProvider) -> None:
        raise NotImplementedError()

    @abstractmethod
    def disconnect(self, connection: ConnectionProvider) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def send_personal_message(self, user_id: GenericUUID, message: NotifyMessage) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def send_broadcast_message(self, message: NotifyMessage) -> None:
        raise NotImplementedError()
