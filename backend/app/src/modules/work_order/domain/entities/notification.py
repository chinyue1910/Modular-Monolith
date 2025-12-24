from dataclasses import dataclass, field
from typing import Literal

from src.seedwork.domain.entities import Entity
from ..value_objects import NotificationConfig


@dataclass(kw_only=True)
class Notification(Entity):
    channels: list[Literal["email", "line"]] | None = field(
        default=None, metadata={"description": "通知通道"}
    )
    reject_notify: bool = field(default=False, metadata={"description": "駁回通知"})
    dispatch_notify: NotificationConfig | None = field(
        default=None, metadata={"description": "派工通知"}
    )
    overdue_notify: NotificationConfig | None = field(
        default=None, metadata={"description": "逾期通知"}
    )
    cancel_notify: bool = field(default=False, metadata={"description": "關閉通知"})

    def __post_init__(self) -> None:
        self.channels = list(set(self.channels)) if self.channels else None
