from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class Stocktaker(AggregateRoot):
    name: str | None = field(default=None, metadata={"description": "盤點人姓名"})
