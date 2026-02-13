from dataclasses import dataclass, field
from typing import Literal

from src.seedwork.domain.entities import AggregateRoot

from .notification import Notification


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str | None = field(default=None, metadata={"description": "The name of the plant"})
    notification: Notification = field(
        default_factory=Notification, metadata={"description": "案場下的通知設定"}
    )

    def update_notification(self, channels: list[Literal["email", "line"]] | None) -> None:
        notification = Notification(channels=channels)
        self.notification = notification
