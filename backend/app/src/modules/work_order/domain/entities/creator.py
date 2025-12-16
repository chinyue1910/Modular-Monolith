from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class Creator(Entity):
    name: str | None = field(default=None, metadata={"description": "建立者姓名"})
