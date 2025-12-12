from abc import ABC, abstractmethod


class OtpProvider(ABC):
    @abstractmethod
    def create_secret(self) -> str: ...

    @abstractmethod
    def generate_totp(self, secret: str) -> str: ...

    @abstractmethod
    def generate_totp_qrcode(self, secret: str, name: str, account: str) -> str: ...

    @abstractmethod
    def verify_totp(self, secret: str, code: str) -> bool: ...
