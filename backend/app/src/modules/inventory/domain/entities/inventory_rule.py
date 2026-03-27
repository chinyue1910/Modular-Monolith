from dataclasses import dataclass, field
from datetime import date, time
from typing import cast, final, override

from dateutil.relativedelta import relativedelta

from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ..events import InventoryRuleCreatedEvent, InventoryRuleUpdatedEvent
from ..value_objects import InventoryType


@final
@dataclass(kw_only=True)
class InventoryRule(EventSourced):
    inventory_type: InventoryType = field(metadata={"description": "盤點類型"})
    start: date = field(metadata={"description": "開始日期"})
    end: date = field(metadata={"description": "結束日期"})
    stocktaker_id: GenericUUID = field(metadata={"description": "盤點人ID"})
    interval: relativedelta = field(metadata={"description": "間隔"})
    inventory_time: time = field(metadata={"description": "盤點時間"})
    inventory_item_ids: list[GenericUUID] = field(metadata={"description": "盤點物ID列表"})

    @staticmethod
    def create(
        inventory_type: InventoryType,
        start: date,
        end: date,
        stocktaker_id: GenericUUID,
        interval: relativedelta,
        inventory_time: time,
        inventory_item_ids: list[GenericUUID],
    ) -> "InventoryRule":
        inventory_rule = InventoryRule(
            inventory_type=inventory_type,
            start=start,
            end=end,
            stocktaker_id=stocktaker_id,
            interval=interval,
            inventory_time=inventory_time,
            inventory_item_ids=inventory_item_ids,
        )
        event = InventoryRuleCreatedEvent(
            aggregate_id=inventory_rule.id,
            aggregate_type=InventoryRule.__name__,
            event_type=InventoryRuleCreatedEvent.__name__,
            version=inventory_rule._version + 1,
            inventory_type=inventory_type,
            start=start,
            end=end,
            stocktaker_id=stocktaker_id,
            interval=interval,
            inventory_time=inventory_time,
            inventory_item_ids=inventory_item_ids,
        )
        inventory_rule.register_event(event)
        inventory_rule.apply(event)
        return inventory_rule

    def update(
        self,
        start: date,
        end: date,
        stocktaker_id: GenericUUID,
        interval: relativedelta,
        inventory_time: time,
        inventory_item_ids: list[GenericUUID],
    ) -> None:
        event = InventoryRuleUpdatedEvent(
            aggregate_id=self.id,
            aggregate_type=InventoryRule.__name__,
            event_type=InventoryRuleUpdatedEvent.__name__,
            version=self._version + 1,
            start=start,
            end=end,
            stocktaker_id=stocktaker_id,
            interval=interval,
            inventory_time=inventory_time,
            inventory_item_ids=inventory_item_ids,
        )
        self.register_event(event)
        self.apply(event)

    @override
    def apply(self, event: DomainEvent) -> None:
        match event.event_type:
            case InventoryRuleCreatedEvent.__name__:
                self._when_inventory_rule_created(cast(InventoryRuleCreatedEvent, event))
            case InventoryRuleUpdatedEvent.__name__:
                self._when_inventory_rule_updated(cast(InventoryRuleUpdatedEvent, event))
            case _:
                pass

    def _when_inventory_rule_created(self, event: InventoryRuleCreatedEvent) -> None:
        self.start = event.start
        self.end = event.end
        self.stocktaker_id = event.stocktaker_id
        self.interval = event.interval
        self.inventory_time = event.inventory_time
        self.inventory_item_ids = event.inventory_item_ids

    def _when_inventory_rule_updated(self, event: InventoryRuleUpdatedEvent) -> None:
        self.start = event.start
        self.end = event.end
        self.stocktaker_id = event.stocktaker_id
        self.interval = event.interval
        self.inventory_time = event.inventory_time
        self.inventory_item_ids = event.inventory_item_ids
