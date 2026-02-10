from src.modules.work_order.application import work_order_module

from ...domain.events import MaintenanceRuleVirtualWorkOrderScheduledEvent
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ...domain.value_objects import MaintenanceRuleStatus


@work_order_module.register_handler(MaintenanceRuleVirtualWorkOrderScheduledEvent)
async def maintenance_rule_virtual_work_order_scheduled(
    event: MaintenanceRuleVirtualWorkOrderScheduledEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
) -> None:
    events = await maintenance_rule_repository.get_event_history(event.aggregate_id)

    maintenance_rule_virtual_work_order_scheduled_event = next(
        (
            maintenance_rule_event
            for maintenance_rule_event in reversed(events)
            if isinstance(maintenance_rule_event, MaintenanceRuleVirtualWorkOrderScheduledEvent)
            and maintenance_rule_event.recurrence_at.strftime("%Y-%m-%d %H:%M:%S")
            == event.recurrence_at.strftime("%Y-%m-%d %H:%M:%S")
        ),
    )

    if event.version != maintenance_rule_virtual_work_order_scheduled_event.version:
        return

    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if maintenance_rule.status != MaintenanceRuleStatus.approved:
        return

    if (
        exception := next(
            (
                exception
                for exception in maintenance_rule.maintenance_rule_exceptions
                if exception.recurrence_at == event.recurrence_at
            ),
            None,
        )
    ) is not None and exception.is_cancelled:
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
        notify_message=f"維運規則 {maintenance_rule.info.title} 工單 {maintenance_rule.info.info} 即將派工",
    )
