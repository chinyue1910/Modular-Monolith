from datetime import date

from src.modules.work_order.application import work_order_module

from ...domain.events import PlantDispatchNotificationUpdatedEvent
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ...domain.value_objects import (
    MaintenanceRuleStatus,
    IntervalDaysRule,
    UntilEndRule,
    TimesEndRule,
)


@work_order_module.register_handler(PlantDispatchNotificationUpdatedEvent)
async def plant_dispatch_notification_updated(
    event: PlantDispatchNotificationUpdatedEvent,
    plant_repository: PlantRepository,
    maintenance_rule_repository: MaintenanceRuleRepository,
) -> None:
    if (plant := await plant_repository.get_by_id(event.aggregate_id)) is None:
        return

    if plant.notification.dispatch_notify is None:
        return

    maintenance_rules = await maintenance_rule_repository.get_by_plant_id(
        plant_id=event.aggregate_id,
        status=MaintenanceRuleStatus.approved,
    )

    for maintenance_rule in maintenance_rules:
        if maintenance_rule.status != MaintenanceRuleStatus.approved:
            continue

        if maintenance_rule.recurrence_rule is None:
            maintenance_rule.schedule_virtual_work_order(
                recurrence_at=maintenance_rule.begin_at,
                dispatch_notify_config=plant.notification.dispatch_notify,
            )

        if isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule):
            begin_at = maintenance_rule.begin_at

            if maintenance_rule.end_rule is None:
                while begin_at.date() <= date.today():
                    if begin_at.date() == date.today():
                        maintenance_rule.schedule_virtual_work_order(
                            recurrence_at=begin_at,
                            dispatch_notify_config=plant.notification.dispatch_notify,
                        )

                        break

                    begin_at += maintenance_rule.recurrence_rule.delta

            if isinstance(maintenance_rule.end_rule, UntilEndRule):
                while begin_at.date() <= maintenance_rule.end_rule.end_at:
                    maintenance_rule.schedule_virtual_work_order(
                        recurrence_at=begin_at,
                        dispatch_notify_config=plant.notification.dispatch_notify,
                    )

                    begin_at += maintenance_rule.recurrence_rule.delta

            if isinstance(maintenance_rule.end_rule, TimesEndRule):
                for _ in range(maintenance_rule.end_rule.times):
                    maintenance_rule.schedule_virtual_work_order(
                        recurrence_at=begin_at,
                        dispatch_notify_config=plant.notification.dispatch_notify,
                    )

                    begin_at += maintenance_rule.recurrence_rule.delta
