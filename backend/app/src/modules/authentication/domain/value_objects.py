from dataclasses import dataclass
from ipaddress import IPv4Address

from src.seedwork.domain.value_objects import ValueObject


@dataclass(kw_only=True, frozen=True)
class UserProfile(ValueObject):
    name: str
    email: str
    ip: IPv4Address | None = None


@dataclass(kw_only=True, frozen=True)
class TwoFactorAuthSecret(ValueObject):
    secret: str
    type: str = "TOTP"
