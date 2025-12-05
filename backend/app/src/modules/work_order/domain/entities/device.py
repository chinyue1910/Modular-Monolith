from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class Device(Entity):
    name: str | None = field(default=None, metadata={"description": "設備名稱"})
