from dataclasses import dataclass, field
from datetime import date, time

from dateutil.relativedelta import relativedelta

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import InventoryType


@dataclass(kw_only=True)
class InventoryRuleCreatedEvent(DomainEvent):
    inventory_type: InventoryType = field(metadata={"description": "盤點類型"})
    start: date = field(metadata={"description": "開始日期"})
    end: date = field(metadata={"description": "結束日期"})
    stocktaker_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    interval: relativedelta = field(metadata={"description": "間隔"})
    inventory_time: time = field(metadata={"description": "盤點時間"})
    inventory_item_ids: list[GenericUUID] = field(metadata={"description": "盤點物ID列表"})


@dataclass(kw_only=True)
class InventoryRuleUpdatedEvent(DomainEvent):
    start: date = field(metadata={"description": "開始日期"})
    end: date = field(metadata={"description": "結束日期"})
    stocktaker_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    interval: relativedelta = field(metadata={"description": "間隔"})
    inventory_time: time = field(metadata={"description": "盤點時間"})
    inventory_item_ids: list[GenericUUID] = field(metadata={"description": "盤點物ID列表"})
