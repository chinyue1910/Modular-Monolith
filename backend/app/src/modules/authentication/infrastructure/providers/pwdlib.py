from pwdlib import PasswordHash

from ...application.providers import PasswordProvider


class PwdlibPasswordProvider(PasswordProvider):
    def __init__(self):
        self._password_hash = PasswordHash.recommended()

    def hash_password(self, plain_password: str) -> str:
        return self._password_hash.hash(plain_password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return self._password_hash.verify(plain_password, hashed_password)
