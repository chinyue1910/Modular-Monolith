from dataclasses import dataclass, field
from datetime import datetime
from ipaddress import IPv4Address

from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.entities import AggregateRoot

from .value_objects import UserProfile


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str = field(metadata={"description": "Unique account identifier"})
    profile: UserProfile = field(metadata={"description": "User profile"})
    password: str = field(metadata={"description": "Hashed password"})
    two_factor: TwoFactorAuthSecret = field(
        metadata={"description": "Two-factor authentication secret"}
    )
    verified_at: datetime | None = field(
        default=None, metadata={"description": "Timestamp when the user's email was verified"}
    )
    permissions: list[str] = field(
        default_factory=list,
        repr=False,
        metadata={"description": "List of permissions assigned to the user"},
    )

    @property
    def is_root(self) -> bool:
        return self.account == "root"

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None

    @property
    def first_login(self) -> bool:
        return self.profile.ip is None

    def change_password(self, hashed_password: str) -> None:
        self.password = hashed_password

    def verify_email(self) -> None:
        self.verified_at = datetime.now()

    def verify_two_factor(self, ip: IPv4Address) -> None:
        self.profile = UserProfile(name=self.profile.name, email=self.profile.email, ip=ip)
