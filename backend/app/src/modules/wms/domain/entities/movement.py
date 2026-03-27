from datetime import datetime
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID
from ..value_objects import MovementRecord


@dataclass(kw_only=True)
class Movement(AggregateRoot):
    timestamp: datetime = field(metadata={"description": "時間"})
    reason: str = field(metadata={"description": "原因"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    operator: str | None = field(default=None, metadata={"description": "操作者"})
    records: list[MovementRecord] = field(
        default_factory=list, metadata={"description": "異動紀錄"}
    )

    @staticmethod
    def create(timestamp: datetime, reason: str, remark: str | None) -> "Movement":
        return Movement(timestamp=timestamp, reason=reason, remark=remark)

    def add_record(
        self,
        type: Literal["in", "out"],
        material_id: GenericUUID,
        quantity: Decimal,
        remark: str | None,
    ) -> None:
        self.records.append(
            MovementRecord(type=type, material_id=material_id, quantity=quantity, remark=remark)
        )
