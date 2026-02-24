from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import (
    CriteriaCategorization,
    EvaluationType,
    ThresholdCriteria,
    DeviationCriteria,
)
from .sensor_tag import SensorTag
from typing import Literal


@dataclass(kw_only=True)
class Condition(Entity):
    sensor_tag: SensorTag = field(metadata={"description": "感測器標籤"})
    criteria_categorization: CriteriaCategorization = field(metadata={"description": "判斷類型"})

    @staticmethod
    def create(
        sensor_tag_id: GenericUUID,
        evaluation_type: EvaluationType,
        operator: Literal["gt", "ge", "eq", "le", "lt"],
        value: float,
        percentage: float = 0,
        offset: int | None = None,
    ) -> "Condition":
        match evaluation_type:
            case EvaluationType.threshold:
                return Condition(
                    sensor_tag=SensorTag(id=sensor_tag_id),
                    criteria_categorization=ThresholdCriteria(
                        evaluation_type=evaluation_type,
                        operator=operator,
                        value=value,
                        percentage=percentage,
                    ),
                )
            case EvaluationType.deviation:
                assert offset is not None, "Offset is required for deviation criteria"
                return Condition(
                    sensor_tag=SensorTag(id=sensor_tag_id),
                    criteria_categorization=DeviationCriteria(
                        evaluation_type=evaluation_type,
                        operator=operator,
                        value=value,
                        offset=offset,
                    ),
                )

    @property
    def description(self) -> str:
        return f"當 {self.sensor_tag.name} 值 {self.criteria_categorization.description}"

    def evaluate(self, values: dict[GenericUUID, list[float | None]]) -> bool:
        return self.criteria_categorization.evaluate(values[self.sensor_tag.id])
