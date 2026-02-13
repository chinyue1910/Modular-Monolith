from dataclasses import dataclass, field
from typing import Literal

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class Notification(Entity):
    channels: list[Literal["email", "line"]] | None = field(
        default=None, metadata={"description": "通知通道"}
    )

    def __post_init__(self) -> None:
        self.channels = list(set(self.channels)) if self.channels else None
