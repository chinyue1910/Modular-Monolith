from dataclasses import dataclass, field
from datetime import datetime

from src.modules.alarm.domain.value_objects import AlertSeverity
from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.entities import AggregateRoot

from .plant import Plant


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str = field(metadata={"description": "The account of the user"})
    name: str = field(metadata={"description": "The name of the user"})
    email: str = field(metadata={"description": "The email of the user"})
    password: str = field(metadata={"description": "The hashed password of the user"})
    two_factor: TwoFactorAuthSecret = field(
        metadata={"description": "The two-factor authentication secret of the user"}
    )
    verified_at: datetime | None = field(
        default=None, metadata={"description": "The verification timestamp"}
    )
    alert_severity: AlertSeverity | None = field(
        default=None, metadata={"description": "The alert severity of the user"}
    )
    plants: list["Plant"] = field(
        default_factory=list, metadata={"description": "The plants of the user"}
    )

    @property
    def is_root(self) -> bool:
        return self.name.lower() == "root"

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None
