from abc import ABC, abstractmethod

from src.seedwork.application.providers import SingletonABCMeta


class OtpProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    def create_secret(self) -> str: ...

    @abstractmethod
    def generate_totp(self, secret: str) -> str: ...

    @abstractmethod
    def generate_totp_qrcode(self, secret: str, name: str, account: str) -> str: ...

    @abstractmethod
    def verify_totp(self, secret: str, code: str) -> bool: ...
