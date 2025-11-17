from dataclasses import dataclass, field
from ipaddress import IPv4Address

from src.seedwork.domain.value_objects import ValueObject


@dataclass(kw_only=True, frozen=True)
class UserProfile(ValueObject):
    name: str = field(metadata={"description": "Full name of the user"})
    email: str = field(metadata={"description": "Email address of the user"})
    ip: IPv4Address | None = field(
        default=None, metadata={"description": "Last known IP address of the user"}
    )
