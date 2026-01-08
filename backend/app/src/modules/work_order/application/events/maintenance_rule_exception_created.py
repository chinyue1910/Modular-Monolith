from src.modules.work_order.application import work_order_module

from ...domain.events import (
    MaintenanceRuleExceptionCreatedEvent,
    MaintenanceRuleVirtualWorkOrderMaterializedEvent,
    MaintenanceRuleVirtualWorkOrderScheduledEvent,
)
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ...domain.value_objects import MaintenanceRuleStatus


@work_order_module.add_domain_event_handler(MaintenanceRuleExceptionCreatedEvent)
async def maintenance_rule_exception_created(
    event: MaintenanceRuleExceptionCreatedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
) -> None:
    if event.is_cancelled:
        return

    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if maintenance_rule.status != MaintenanceRuleStatus.approved:
        return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    if plant.notification.dispatch_notify is None:
        return

    event_histories = await maintenance_rule_repository.get_event_history(event.aggregate_id)

    if any(
        isinstance(event_history, MaintenanceRuleVirtualWorkOrderScheduledEvent)
        and event_history.recurrence_at == event.recurrence_at
        for event_history in event_histories
    ):
        maintenance_rule.schedule_virtual_work_order(
            recurrence_at=event.recurrence_at,
            dispatch_notify_config=plant.notification.dispatch_notify,
        )

    if any(
        isinstance(event_history, MaintenanceRuleVirtualWorkOrderMaterializedEvent)
        and event_history.recurrence_at == event.recurrence_at
        for event_history in event_histories
    ):
        maintenance_rule.materialize_virtual_work_order(event.recurrence_at)
