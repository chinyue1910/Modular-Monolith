from src.modules.work_order.application import work_order_module

from ...domain.events import WorkOrderCancelledEvent
from ...domain.repositories import PlantRepository, WorkOrderRepository
from ...domain.value_objects import WorkOrderStatus


@work_order_module.add_domain_event_handler(WorkOrderCancelledEvent)
async def work_order_cancelled(
    event: WorkOrderCancelledEvent,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    if (work_order := await work_order_repository.get_by_id(event.aggregate_id)) is None:
        return

    if work_order.status != WorkOrderStatus.cancelled:
        return

    if (plant := await plant_repository.get_by_device_id(work_order.device.id)) is None:
        return

    if not plant.notification.reject_notify:
        return

    notifyees = {
        audit_log.trigger_by_id
        for audit_log in work_order.audit_logs
        if audit_log.trigger_by_id is not None
    }
    plant.notify(
        notifyee_ids=list(notifyees),
        notify_message=f"工單 {work_order.info.info} 已被 {work_order.cancelled_event.trigger_name if work_order.cancelled_event else '系統'} 關閉",
    )
