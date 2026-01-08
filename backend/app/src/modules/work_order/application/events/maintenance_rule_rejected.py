from src.modules.work_order.application import work_order_module

from ...domain.events import MaintenanceRuleRejectedEvent
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ...domain.value_objects import MaintenanceRuleStatus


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

    if maintenance_rule.status != MaintenanceRuleStatus.rejected:
        return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    if not plant.notification.reject_notify:
        return

    notifyees = {
        audit_log.trigger_by_id
        for audit_log in maintenance_rule.audit_logs
        if audit_log.trigger_by_id is not None
    }
    plant.notify(
        notifyee_ids=list(notifyees),
        notify_message=f"維運規則 {maintenance_rule.info.title} 已被 {maintenance_rule.rejected_event.trigger_name if maintenance_rule.rejected_event else '系統'} 駁回",
    )
