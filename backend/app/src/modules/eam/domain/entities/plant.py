from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot

from .depository import Depository


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    depositories: list[Depository] = field(
        default_factory=list, metadata={"description": "存放位置列表"}
    )
