from src.modules.work_order.application import work_order_module

from ...domain.events import WorkOrderStartedEvent
from ...domain.repositories import PlantRepository, WorkOrderRepository
from ...domain.value_objects import WorkOrderStatus


@work_order_module.add_domain_event_handler(WorkOrderStartedEvent)
async def work_order_started(
    event: WorkOrderStartedEvent,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    if (work_order := await work_order_repository.get_by_id(event.aggregate_id)) is None:
        return

    if work_order.status != WorkOrderStatus.in_progress:
        return

    if (plant := await plant_repository.get_by_device_id(work_order.device.id)) is None:
        return

    if not plant.notification.overdue_notify:
        return

    work_order.schedule_overdue(plant.notification.overdue_notify)
