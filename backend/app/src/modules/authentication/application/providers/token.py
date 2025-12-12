from abc import ABC, abstractmethod


class TokenProvider(ABC):
    @abstractmethod
    def create_access_token(self, subject: str) -> str: ...

    @abstractmethod
    def decode_access_token(self, access_token: str) -> str: ...
