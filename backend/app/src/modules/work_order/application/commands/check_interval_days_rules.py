from collections.abc import Awaitable
from dataclasses import dataclass
from typing import Callable

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command

from ...domain.repositories import MaintenanceRuleRepository
from ...domain.value_objects import RecurrenceType
from .materialize_virtual_work_order import MaterializeVirtualWorkOrderCommand
from .schedule_virtual_work_order import ScheduleVirtualWorkOrderCommand


@dataclass(kw_only=True)
class CheckIntervalDaysRulesCommand(Command): ...


@work_order_module.register_handler(CheckIntervalDaysRulesCommand)
async def check_interval_days_rules(
    maintenance_rule_repository: MaintenanceRuleRepository,
    execute_command: Callable[[Command], Awaitable[None]],
) -> None:
    maintenance_rules = await maintenance_rule_repository.get_active_rules(
        RecurrenceType.interval_days
    )

    for maintenance_rule in maintenance_rules:
        await execute_command(
            ScheduleVirtualWorkOrderCommand(maintenance_rule_id=maintenance_rule.id)
        )
        await execute_command(
            MaterializeVirtualWorkOrderCommand(maintenance_rule_id=maintenance_rule.id)
        )
