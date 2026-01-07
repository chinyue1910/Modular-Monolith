from datetime import datetime, date, timedelta

from src.modules.work_order.application import work_order_module

from ...domain.entities import WorkOrder
from ...domain.events import MaintenanceRuleApprovedEvent
from ...domain.repositories import MaintenanceRuleRepository, WorkOrderRepository, PlantRepository
from ...domain.services import NotificationService
from ...domain.value_objects import IntervalDaysRule, TimesEndRule, UntilEndRule, WorkOrderType


@work_order_module.add_domain_event_handler(MaintenanceRuleApprovedEvent)
async def maintenance_rule_approved(
    event: MaintenanceRuleApprovedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
    notification_service: NotificationService,
) -> None:
    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    assert event.trigger_by_id is None

    if maintenance_rule.recurrence_rule is None:
        match maintenance_rule.work_order_type:
            case WorkOrderType.maintenance:
                if plant.notification.dispatch_notify:
                    notification_service.schedule_notification(
                        maintenance_rule=maintenance_rule,
                        recurrence_at=datetime.combine(
                            maintenance_rule.start_at, maintenance_rule.dispatched_at
                        ),
                        dispatch_notify_config=plant.notification.dispatch_notify,
                    )
            case WorkOrderType.incident:
                work_order = WorkOrder.create(
                    maintenance_rule_id=maintenance_rule.id,
                    work_order_type=maintenance_rule.work_order_type,
                    device_id=maintenance_rule.device.id,
                    info=maintenance_rule.info.info,
                    dispatched_at=datetime.combine(
                        maintenance_rule.start_at, maintenance_rule.dispatched_at
                    ),
                    remark=maintenance_rule.info.remark,
                )
                await work_order_repository.add(work_order)

    if not plant.notification.dispatch_notify:
        return

    if isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule):
        begin_at = maintenance_rule.start_at
        if maintenance_rule.end_rule is None:
            while begin_at - plant.notification.dispatch_notify.delta <= datetime.combine(
                date.today() + timedelta(days=1), datetime.max.time()
            ):
                notification_service.schedule_notification(
                    maintenance_rule=maintenance_rule,
                    recurrence_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    dispatch_notify_config=plant.notification.dispatch_notify,
                )
                begin_at += maintenance_rule.recurrence_rule.delta
            return

        if isinstance(maintenance_rule.end_rule, UntilEndRule):
            while begin_at - plant.notification.dispatch_notify.delta <= min(
                maintenance_rule.end_rule.end_at,
                datetime.combine(date.today() + timedelta(days=1), datetime.max.time()),
            ):
                notification_service.schedule_notification(
                    maintenance_rule=maintenance_rule,
                    recurrence_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    dispatch_notify_config=plant.notification.dispatch_notify,
                )
                begin_at += maintenance_rule.recurrence_rule.delta
            return

        if isinstance(maintenance_rule.end_rule, TimesEndRule):
            for _ in range(maintenance_rule.end_rule.times):
                if begin_at - plant.notification.dispatch_notify.delta > datetime.combine(
                    date.today() + timedelta(days=1), datetime.max.time()
                ):
                    break

                notification_service.schedule_notification(
                    maintenance_rule=maintenance_rule,
                    recurrence_at=datetime.combine(begin_at, maintenance_rule.dispatched_at),
                    dispatch_notify_config=plant.notification.dispatch_notify,
                )
                begin_at += maintenance_rule.recurrence_rule.delta
            return
