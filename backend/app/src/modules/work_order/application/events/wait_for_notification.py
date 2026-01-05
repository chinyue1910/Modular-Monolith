from src.modules.work_order.application import work_order_module

from ...domain.events import WaitForNotificationEvent
from ...domain.repositories import (
    InstantCacheRepository,
    MaintenanceRuleRepository,
    PlantRepository,
    WorkOrderRepository,
)
from ...domain.entities import InstantCache, WorkOrder
from ...domain.value_objects import WorkOrderStatus


@work_order_module.add_domain_event_handler(WaitForNotificationEvent)
async def wait_for_notification(
    event: WaitForNotificationEvent,
    instant_cache_repository: InstantCacheRepository,
    maintenance_rule_repository: MaintenanceRuleRepository,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    instant: InstantCache | WorkOrder

    match event.aggregate_type:
        case "InstantCache":
            if (
                instant_cache := await instant_cache_repository.get_by_id(event.aggregate_id)
            ) is None:
                return

            instant = instant_cache
        case "WorkOrder":
            if (work_order := await work_order_repository.get_by_id(event.aggregate_id)) is None:
                return

            if work_order.status != WorkOrderStatus.in_progress:
                return

            instant = work_order
        case _:
            return

    if instant.reminder_version != event.reminder_version:
        return

    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(instant.maintenance_rule_id)
    ) is None:
        return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    match event.aggregate_type:
        case "InstantCache":
            if not plant.notification.dispatch_notify:
                return
        case "WorkOrder":
            if not plant.notification.overdue_notify:
                return

    notifyees = {
        audit_log.trigger_by_id
        for audit_log in maintenance_rule.audit_logs
        if audit_log.trigger_by_id is not None
    }

    plant.notify(
        notifyee_ids=list(notifyees),
        notify_message=f"維運規則 {maintenance_rule.info.title} 工單 {instant.info} {'即將派工' if event.aggregate_type == 'InstantCache' else '即將逾期'}",
    )
