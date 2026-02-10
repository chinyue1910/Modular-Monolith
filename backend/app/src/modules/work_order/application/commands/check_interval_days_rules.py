from dataclasses import dataclass
from datetime import date

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command

from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ...domain.value_objects import IntervalDaysRule, MaintenanceRuleStatus, RecurrenceType


@dataclass(kw_only=True)
class CheckIntervalDaysRulesCommand(Command): ...


@work_order_module.register_handler(CheckIntervalDaysRulesCommand)
async def check_interval_days_rules(
    maintenance_rule_repository: MaintenanceRuleRepository, plant_repository: PlantRepository
) -> None:
    maintenance_rules = await maintenance_rule_repository.get_active_rules(
        RecurrenceType.interval_days
    )

    for maintenance_rule in maintenance_rules:
        if maintenance_rule.status != MaintenanceRuleStatus.approved:
            continue

        if not isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule):
            continue

        if maintenance_rule.end_rule is not None:
            continue

        if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
            continue

        begin_at = maintenance_rule.begin_at
        while begin_at.date() <= date.today():
            if begin_at.date() == date.today():
                maintenance_rule.materialize_virtual_work_order(recurrence_at=begin_at)

                if plant.notification.dispatch_notify is not None:
                    maintenance_rule.schedule_virtual_work_order(
                        recurrence_at=begin_at,
                        dispatch_notify_config=plant.notification.dispatch_notify,
                    )

                break

            begin_at += maintenance_rule.recurrence_rule.delta
