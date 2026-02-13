from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import CriteriaCategorization


@dataclass(kw_only=True)
class Condition(Entity):
    sensor_tag_id: GenericUUID = field(metadata={"description": "感測器標籤ID"})
    criteria_categorization: CriteriaCategorization = field(metadata={"description": "判斷類型"})
