from typing import Literal

from src.modules.work_order.application import work_order_module

from ...domain.events import InstantCacheWaitForNotificationEvent
from ...domain.repositories import (
    InstantCacheRepository,
    MaintenanceRuleRepository,
    PlantRepository,
)


@work_order_module.add_domain_event_handler(InstantCacheWaitForNotificationEvent)
async def instant_cache_wait_for_notification(
    event: InstantCacheWaitForNotificationEvent,
    instant_cache_repository: InstantCacheRepository,
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
) -> None:
    if (instant_cache := await instant_cache_repository.get_by_id(event.aggregate_id)) is None:
        return

    if instant_cache.timestamp.updated_at != event.occurred_on:
        return

    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    if not plant.notification.dispatch_notify:
        return

    notifyees = {
        audit_log.trigger_by_id
        for audit_log in maintenance_rule.audit_logs
        if audit_log.trigger_by_id is not None
    }

    plant.notify(
        notifyee_ids=list(notifyees),
        notify_message=f"維運規則 {maintenance_rule.info.title} 工單 {instant_cache.info} 已建立",
    )
