from src.modules.work_order.application import work_order_module

from ...domain.entities import WorkOrder
from ...domain.events import MaintenanceRuleVirtualWorkOrderMaterializedEvent
from ...domain.repositories import MaintenanceRuleRepository, WorkOrderRepository
from ...domain.value_objects import MaintenanceRuleStatus


@work_order_module.register_handler(MaintenanceRuleVirtualWorkOrderMaterializedEvent)
async def maintenance_rule_virtual_work_order_materialized(
    event: MaintenanceRuleVirtualWorkOrderMaterializedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    work_order_repository: WorkOrderRepository,
) -> None:
    events = await maintenance_rule_repository.get_event_history(event.aggregate_id)

    maintenance_rule_virtual_work_order_materialized_event = next(
        (
            maintenance_rule_event
            for maintenance_rule_event in reversed(events)
            if isinstance(maintenance_rule_event, MaintenanceRuleVirtualWorkOrderMaterializedEvent)
            and maintenance_rule_event.recurrence_at.strftime("%Y-%m-%d %H:%M:%S")
            == event.recurrence_at.strftime("%Y-%m-%d %H:%M:%S")
        ),
    )

    if event.version != maintenance_rule_virtual_work_order_materialized_event.version:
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

    work_order = WorkOrder.create(
        maintenance_rule_id=maintenance_rule.id,
        work_order_type=maintenance_rule.work_order_type,
        device_id=maintenance_rule.device.id,
        info=maintenance_rule.info.info,
        dispatched_at=event.recurrence_at if exception is None else exception.dispatched_at,
        remark=maintenance_rule.info.remark,
    )
    await work_order_repository.add(work_order)
