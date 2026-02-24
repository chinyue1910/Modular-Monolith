import statistics
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Literal, override

from src.seedwork.domain.value_objects import GenericUUID, ValueObject


class AlertSeverity(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class EvaluationType(StrEnum):
    threshold = "threshold"
    deviation = "deviation"


class ConditionStrategy(StrEnum):
    all = "all"
    any = "any"


@dataclass(kw_only=True, frozen=True)
class CriteriaCategorization(ValueObject, ABC):
    evaluation_type: EvaluationType = field(metadata={"description": "判斷類型"})
    operator: Literal["gt", "ge", "eq", "le", "lt"] = field(metadata={"description": "運算子"})
    value: float = field(metadata={"description": "值"})

    @property
    def description(self) -> str:
        match self.operator:
            case "gt":
                return f"> {Decimal(self.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"
            case "ge":
                return f">= {Decimal(self.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"
            case "eq":
                return f"= {Decimal(self.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"
            case "le":
                return f"<= {Decimal(self.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"
            case "lt":
                return f"< {Decimal(self.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"

    @abstractmethod
    def evaluate(self, values: list[float | None]) -> bool:
        raise NotImplementedError()


@dataclass(kw_only=True, frozen=True)
class ThresholdCriteria(CriteriaCategorization):
    percentage: float = field(default=0, metadata={"description": "百分比"})
    computed_value: float = field(init=False, metadata={"description": "計算值"})

    def __post_init__(self):
        if self.percentage > 1:
            object.__setattr__(self, "computed_value", self.value * (1 + self.percentage / 100))
        elif self.percentage < 0:
            object.__setattr__(self, "computed_value", self.value * (1 - self.percentage / 100))
        else:
            object.__setattr__(self, "computed_value", self.value)

    @property
    @override
    def description(self) -> str:
        return f"{super().description} (容許誤差{Decimal(self.percentage).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%)"

    @override
    def evaluate(self, values: list[float | None]) -> bool:
        if (evaluate_value := values[-1]) is None:
            return False

        match self.operator:
            case "gt":
                return evaluate_value > self.computed_value
            case "ge":
                return evaluate_value >= self.computed_value
            case "eq":
                return evaluate_value == self.computed_value
            case "le":
                return evaluate_value <= self.computed_value
            case "lt":
                return evaluate_value < self.computed_value


@dataclass(kw_only=True, frozen=True)
class DeviationCriteria(CriteriaCategorization):
    offset: int = field(metadata={"description": "時間區段(分鐘)"})

    def __post_init__(self):
        if not 5 <= self.offset <= 60:
            raise ValueError("offset must be between 5 and 60")

    @override
    def evaluate(self, values: list[float | None]) -> bool:
        evaluate_values = [v for v in values[: self.offset] if v is not None]
        match self.operator:
            case "gt":
                return statistics.stdev(evaluate_values) > self.value
            case "ge":
                return statistics.stdev(evaluate_values) >= self.value
            case "eq":
                return statistics.stdev(evaluate_values) == self.value
            case "le":
                return statistics.stdev(evaluate_values) <= self.value
            case "lt":
                return statistics.stdev(evaluate_values) < self.value


@dataclass(kw_only=True, frozen=True)
class NotificationPolicy(ValueObject):
    required_consecutive_occurrences: int = field(
        default=1, metadata={"description": "連續觸發次數"}
    )
    delay_between_notifications: int = field(default=0, metadata={"description": "通知間隔(分鐘)"})


@dataclass(kw_only=True, frozen=True)
class Acknowledgment(ValueObject):
    acknowledged_at: datetime = field(metadata={"description": "時間"})
    acknowledged_by_id: GenericUUID = field(metadata={"description": "確認者ID"})
    acknowledged_by_name: str | None = field(default=None, metadata={"description": "確認者名稱"})
    message: str | None = field(default=None, metadata={"description": "處理訊息"})
