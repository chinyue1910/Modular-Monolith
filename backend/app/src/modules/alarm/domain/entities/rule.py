from dataclasses import dataclass, field
from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class Rule(AggregateRoot):
    name: str = field(metadata={"description": "規則名稱"})
    code: str = field(metadata={"description": "告警代號"})
    message: str = field(metadata={"description": "告警訊息"})
