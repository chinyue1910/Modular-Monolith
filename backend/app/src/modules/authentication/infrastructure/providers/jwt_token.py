import secrets
from datetime import datetime, timedelta
from typing import Any, override, cast
from collections.abc import Callable

import jwt
from jwt import InvalidTokenError

from src.seedwork.application.exceptions import ApplicationException

from ...application.providers import TokenProvider


jwt_encode = cast(Callable[[dict[str, Any], str, str], str], jwt.encode)
jwt_decode = cast(Callable[[str, str, list[str]], dict[str, Any]], jwt.decode)


class JwtTokenProvider(TokenProvider):
    def __init__(
        self,
        secret_key: str = "secrets.token_urlsafe()",
        # secret_key: str = secrets.token_urlsafe(),
        algorithm: str = "HS256",
        expires_delta: timedelta | None = None,
    ):
        self.secret_key: str = secret_key
        self.algorithm: str = algorithm
        self.expires_delta: timedelta | None = expires_delta or timedelta(days=1)

    @override
    def create_access_token(self, subject: str) -> str:
        expire = datetime.now() + (self.expires_delta or timedelta(days=1))
        payload = {"sub": subject, "exp": expire}
        return jwt_encode(payload, self.secret_key, self.algorithm)

    @override
    def decode_access_token(self, access_token: str) -> str:
        try:
            payload: dict[Any, Any] = jwt_decode(access_token, self.secret_key, [self.algorithm])
            account: str | None = payload.get("sub")
            if account is None:
                raise ApplicationException("認證失敗", 401)
            return account
        except InvalidTokenError:
            raise ApplicationException("認證失敗", 401)
