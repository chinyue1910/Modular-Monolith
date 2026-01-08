from src.modules.work_order.application import work_order_module

from ...domain.events import WorkOrderOverdueScheduledEvent
from ...domain.repositories import PlantRepository, WorkOrderRepository
from ...domain.value_objects import WorkOrderStatus


@work_order_module.add_domain_event_handler(WorkOrderOverdueScheduledEvent)
async def work_order_overdue_scheduled(
    event: WorkOrderOverdueScheduledEvent,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    events = await work_order_repository.get_event_history(event.aggregate_id)

    work_order_overdue_scheduled_event = next(
        (
            event
            for event in reversed(events)
            if event.event_type == WorkOrderOverdueScheduledEvent.__name__
        ),
    )

    if event.version != work_order_overdue_scheduled_event.version:
        return

    if (work_order := await work_order_repository.get_by_id(event.aggregate_id)) is None:
        return

    if work_order.status != WorkOrderStatus.in_progress:
        return

    if not work_order.is_overdue:
        return

    if (plant := await plant_repository.get_by_device_id(work_order.device.id)) is None:
        return

    if not plant.notification.overdue_notify:
        return

    notifyees = {
        audit_log.trigger_by_id
        for audit_log in work_order.audit_logs
        if audit_log.trigger_by_id is not None
    }

    plant.notify(
        notifyee_ids=list(notifyees), notify_message=f"工單 {work_order.info.info} 即將逾期"
    )
