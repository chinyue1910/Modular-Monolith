from src.modules.work_order.application import work_order_module

from ...domain.events import MaintenanceRuleExceptionCreatedEvent
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ...domain.value_objects import MaintenanceRuleStatus


@work_order_module.register_handler(MaintenanceRuleExceptionCreatedEvent)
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

    maintenance_rule.schedule_virtual_work_order(
        recurrence_at=event.recurrence_at,
        dispatch_notify_config=plant.notification.dispatch_notify,
    )

    maintenance_rule.materialize_virtual_work_order(event.recurrence_at)
