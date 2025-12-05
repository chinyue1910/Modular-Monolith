from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class Plant(Entity):
    name: str | None = field(default=None, metadata={"description": "Name of the plant"})
