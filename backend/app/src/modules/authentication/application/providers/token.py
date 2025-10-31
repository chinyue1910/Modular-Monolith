from abc import ABC, abstractmethod

from src.seedwork.application.providers import SingletonABCMeta


class TokenProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    def create_access_token(self, subject: str) -> str: ...

    @abstractmethod
    def decode_access_token(self, access_token: str) -> str: ...
