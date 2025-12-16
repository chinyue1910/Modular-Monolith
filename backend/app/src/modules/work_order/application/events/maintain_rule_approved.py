from datetime import datetime, timedelta

from src.modules.work_order.application import work_order_module

from ...domain.entities import WorkOrder, MaintainRule
from ...domain.events import MaintainRuleApprovedEvent
from ...domain.repositories import MaintainRuleRepository, WorkOrderRepository
from ...domain.value_objects import (
    WorkOrderType,
    RecurrenceType,
    EndRuleType,
    TimesEndRule,
    UntilEndRule,
)
from ..services import InstantCacheService


async def _create_single_work_order(
    maintain_rule: MaintainRule,
    work_order_repository: WorkOrderRepository,
) -> None:
    work_order = WorkOrder.create(
        work_order_type=maintain_rule.work_order_type,
        device_id=maintain_rule.device.id,
        info=maintain_rule.info.info,
        dispatch_at=datetime.combine(maintain_rule.start_at.date(), maintain_rule.dispatch_at)
        if maintain_rule.start_at.time() <= maintain_rule.dispatch_at
        else datetime.combine(
            maintain_rule.start_at.date() + timedelta(days=1), maintain_rule.dispatch_at
        ),
        remark=maintain_rule.info.remark,
    )
    await work_order_repository.add(work_order)


@work_order_module.add_domain_event_handler(MaintainRuleApprovedEvent)
async def maintain_rule_approved(
    event: MaintainRuleApprovedEvent,
    instant_cache_service: InstantCacheService,
    maintain_rule_repository: MaintainRuleRepository,
    work_order_repository: WorkOrderRepository,
) -> None:
    maintain_rule = await maintain_rule_repository.get_by_id(event.aggregate_id)
    if maintain_rule is None:
        return

    if maintain_rule.recurrence_rule is None:
        return await _create_single_work_order(maintain_rule, work_order_repository)
