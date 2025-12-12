from typing import override

import pyotp
import qrcode

from src.config import default_settings

from ...application.providers import OtpProvider


class TotpProvider(OtpProvider):
    def __init__(self, issuer: str = default_settings.PROJECT_NAME):
        self.issuer: str = issuer

    @override
    def create_secret(self) -> str:
        return pyotp.random_base32()

    @override
    def generate_totp(self, secret: str) -> str:
        totp = pyotp.TOTP(secret)
        return totp.now()

    @override
    def generate_totp_qrcode(self, secret: str, name: str, account: str) -> str:
        totp = pyotp.totp.TOTP(secret)
        uri = totp.provisioning_uri(name=name, issuer_name=self.issuer)
        file_path = f"/tmp/QR_code_{account}.png"
        with open(file_path, "wb") as f:
            qrcode.make(uri).save(f)
        return file_path

    @override
    def verify_totp(self, secret: str, code: str) -> bool:
        totp = pyotp.TOTP(secret)
        return totp.verify(code)
