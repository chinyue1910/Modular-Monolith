from datetime import datetime

from dateutil.relativedelta import relativedelta

from src.modules.work_order.application import work_order_module

from ...domain.entities import WorkOrder
from ...domain.events import MaintenanceRuleApprovedEvent
from ...domain.repositories import MaintenanceRuleRepository, WorkOrderRepository
from ...domain.value_objects import IntervalDaysRule, TimesEndRule, UntilEndRule, WorkOrderType
from ..services import InstantCacheService


@work_order_module.add_domain_event_handler(MaintenanceRuleApprovedEvent)
async def maintenance_rule_approved(
    event: MaintenanceRuleApprovedEvent,
    instant_cache_service: InstantCacheService,
    maintenance_rule_repository: MaintenanceRuleRepository,
    work_order_repository: WorkOrderRepository,
) -> None:
    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if maintenance_rule.recurrence_rule is None:
        match maintenance_rule.work_order_type:
            case WorkOrderType.maintenance:
                await instant_cache_service.add(
                    maintenance_rule_id=maintenance_rule.id,
                    recurrence_at=datetime.combine(
                        maintenance_rule.start_at, maintenance_rule.dispatched_at
                    ),
                    info=maintenance_rule.info.info,
                    device_id=maintenance_rule.device.id,
                    dispatched_at=datetime.combine(
                        maintenance_rule.start_at, maintenance_rule.dispatched_at
                    ),
                    remark=maintenance_rule.info.remark,
                )
            case WorkOrderType.incident:
                work_order = WorkOrder.create(
                    correlation_id=event.correlation_id,
                    maintenance_rule_id=maintenance_rule.id,
                    work_order_type=maintenance_rule.work_order_type,
                    device_id=maintenance_rule.device.id,
                    info=maintenance_rule.info.info,
                    dispatched_at=datetime.combine(
                        maintenance_rule.start_at, maintenance_rule.dispatched_at
                    ),
                    remark=maintenance_rule.info.remark,
                )
                await work_order_repository.add(work_order)

    if isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule):
        if maintenance_rule.end_rule is None:
            begin_at = maintenance_rule.start_at
            end_at = begin_at + relativedelta(year=1)
            while begin_at <= end_at:
                await instant_cache_service.add(
                    maintenance_rule_id=maintenance_rule.id,
                    recurrence_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    info=maintenance_rule.info.info,
                    device_id=maintenance_rule.device.id,
                    dispatched_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    remark=maintenance_rule.info.remark,
                )
                begin_at += maintenance_rule.recurrence_rule.delta
            return

        if isinstance(maintenance_rule.end_rule, UntilEndRule):
            begin_at = maintenance_rule.start_at
            while begin_at <= maintenance_rule.end_rule.end_at:
                await instant_cache_service.add(
                    maintenance_rule_id=maintenance_rule.id,
                    recurrence_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    info=maintenance_rule.info.info,
                    device_id=maintenance_rule.device.id,
                    dispatched_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    remark=maintenance_rule.info.remark,
                )
            return

        if isinstance(maintenance_rule.end_rule, TimesEndRule):
            begin_at = maintenance_rule.start_at
            for _ in range(maintenance_rule.end_rule.times):
                await instant_cache_service.add(
                    maintenance_rule_id=maintenance_rule.id,
                    recurrence_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    info=maintenance_rule.info.info,
                    device_id=maintenance_rule.device.id,
                    dispatched_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    remark=maintenance_rule.info.remark,
                )
                begin_at += maintenance_rule.recurrence_rule.delta
            return
