from src.modules.work_order.application import work_order_module

from ...domain.events import MaintenanceRuleRejectedEvent, PlantNotificationTriggeredEvent
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository


@work_order_module.add_domain_event_handler(MaintenanceRuleRejectedEvent)
async def maintenance_rule_rejected(
    event: MaintenanceRuleRejectedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
) -> None:
    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    if not plant.notification.reject_notify:
        return

    notifyees = {audit_log.trigger_by_id for audit_log in maintenance_rule.audit_logs}
