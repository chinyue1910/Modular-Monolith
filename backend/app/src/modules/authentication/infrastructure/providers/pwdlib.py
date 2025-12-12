from typing import override

from pwdlib import PasswordHash

from ...application.providers import PasswordProvider


class PwdlibPasswordProvider(PasswordProvider):
    def __init__(self):
        self._password_hash: PasswordHash = PasswordHash.recommended()

    @override
    def hash_password(self, plain_password: str) -> str:
        return self._password_hash.hash(plain_password)

    @override
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return self._password_hash.verify(plain_password, hashed_password)
