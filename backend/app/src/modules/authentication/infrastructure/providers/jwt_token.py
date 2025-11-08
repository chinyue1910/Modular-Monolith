import secrets
from datetime import datetime, timedelta

import jwt
from jwt import InvalidTokenError

from src.seedwork.application.exceptions import ApplicationException

from ...application.providers import TokenProvider


class JwtTokenProvider(TokenProvider):
    def __init__(
        self,
        secret_key: str = "secrets.token_urlsafe()",
        # secret_key: str = secrets.token_urlsafe(),
        algorithm: str = "HS256",
        expires_delta: timedelta = timedelta(days=1),
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expires_delta = expires_delta

    def create_access_token(self, subject: str) -> str:
        expire = datetime.now() + self.expires_delta
        payload = {"sub": subject, "exp": expire}
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def decode_access_token(self, access_token: str) -> str:
        try:
            payload: dict = jwt.decode(access_token, self.secret_key, algorithms=[self.algorithm])
            account: str | None = payload.get("sub")
            if account is None:
                raise ApplicationException("認證失敗", 401)
            return account
        except InvalidTokenError:
            raise ApplicationException("認證失敗", 401)
