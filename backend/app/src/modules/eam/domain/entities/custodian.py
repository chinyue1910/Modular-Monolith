from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class Custodian(AggregateRoot):
    name: str | None = field(default=None, metadata={"description": "保管人姓名"})
