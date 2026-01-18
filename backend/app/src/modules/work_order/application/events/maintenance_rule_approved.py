from collections.abc import Awaitable
from typing import Callable

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command

from ...domain.events import MaintenanceRuleApprovedEvent
from ...domain.repositories import MaintenanceRuleRepository
from ...domain.value_objects import MaintenanceRuleStatus
from ..commands import MaterializeVirtualWorkOrderCommand, ScheduleVirtualWorkOrderCommand


@work_order_module.register_handler(MaintenanceRuleApprovedEvent)
async def maintenance_rule_approved(
    event: MaintenanceRuleApprovedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    execute_command: Callable[[Command], Awaitable[None]],
) -> None:
    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if maintenance_rule.status != MaintenanceRuleStatus.approved:
        return

    await execute_command(ScheduleVirtualWorkOrderCommand(maintenance_rule_id=event.aggregate_id))
    await execute_command(
        MaterializeVirtualWorkOrderCommand(maintenance_rule_id=event.aggregate_id)
    )
