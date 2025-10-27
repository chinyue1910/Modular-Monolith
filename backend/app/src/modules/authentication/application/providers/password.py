from abc import ABC, abstractmethod

from src.seedwork.application.providers import SingletonABCMeta


class PasswordProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    def hash_password(self, plain_password: str) -> str: ...

    @abstractmethod
    def verify_password(self, plain_password: str, hashed_password: str) -> bool: ...
