from datetime import datetime, timedelta

from src.modules.iot_infra.domain.events import MinDataAppendedEvent
from src.modules.work_order.application import work_order_module

from ...domain.repositories import (
    MaintenanceRuleRepository,
    InstantCacheRepository,
    WorkOrderRepository,
)
from ...domain.services import InstantCacheNotificationService
from ...domain.value_objects import RunningHoursRule
from ..services import RawDataService


@work_order_module.add_domain_event_handler(MinDataAppendedEvent)
async def min_data_appended(
    event: MinDataAppendedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    instant_cache_notification_service: InstantCacheNotificationService,
    instant_cache_repository: InstantCacheRepository,
    work_order_repository: WorkOrderRepository,
    raw_data_service: RawDataService,
) -> None:
    maintenance_rules = await maintenance_rule_repository.get_active_run_hour_rules(
        event.aggregate_id
    )

    for maintenance_rule in maintenance_rules:
        last_triggered_at = (
            maintenance_rule.trigger_life_cycle.last_triggered_at
            or datetime.combine(maintenance_rule.start_at, datetime.min.time())
        )

        if (
            not isinstance(maintenance_rule.recurrence_rule, RunningHoursRule)
            or await raw_data_service.get_running_hours(
                sensor_tag_id=event.aggregate_id,
                start_at=last_triggered_at,
            )
            < maintenance_rule.recurrence_rule.hours
        ):
            continue

        recurrence_at = datetime.combine(
            datetime.now().date()
            if maintenance_rule.dispatched_at < datetime.now().time()
            else datetime.now().date() + timedelta(days=1),
            maintenance_rule.dispatched_at,
        )

        if (
            instant_cache := await instant_cache_repository.get_by_maintenance_rule_recurrence_at(
                maintenance_rule_id=maintenance_rule.id,
                recurrence_at=recurrence_at,
            )
        ) is not None:
            continue

        await instant_cache_notification_service.create_instant_cache(
            maintenance_rule=maintenance_rule, recurrence_at=recurrence_at
        )
