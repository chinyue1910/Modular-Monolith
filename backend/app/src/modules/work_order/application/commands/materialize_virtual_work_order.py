from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.events import MaintenanceRuleVirtualWorkOrderMaterializedEvent
from ...domain.repositories import MaintenanceRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import (
    IntervalDaysRule,
    MaintenanceRuleStatus,
    TimesEndRule,
    UntilEndRule,
    WorkOrderType,
)


@dataclass(kw_only=True)
class MaterializeVirtualWorkOrderCommand(Command):
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則ID"})
    force: bool = field(default=False, metadata={"description": "是否強制排程"})


def _should_trigger(events: list[DomainEvent], recurrence_at: datetime) -> bool:
    if not events:
        return True

    if any(
        isinstance(event, MaintenanceRuleVirtualWorkOrderMaterializedEvent)
        and event.recurrence_at == recurrence_at
        for event in events
    ):
        return False

    return True


@work_order_module.add_command_handler(MaterializeVirtualWorkOrderCommand)
async def materialize_virtual_work_order(
    command: MaterializeVirtualWorkOrderCommand,
    maintenance_rule_repository: MaintenanceRuleRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    assert command.trigger_by_id is not None

    maintenance_rule = await access_policy_service.can_access_maintenance_rule(
        maintenance_rule_id=command.maintenance_rule_id,
        current_user_id=command.trigger_by_id,
    )

    if maintenance_rule.status != MaintenanceRuleStatus.approved:
        return

    max_datetime = datetime.combine(date.today() + timedelta(days=1), datetime.max.time())

    events = await maintenance_rule_repository.get_event_history(maintenance_rule.id)

    if maintenance_rule.recurrence_rule is None:
        if not command.force and not _should_trigger(events, maintenance_rule.begin_at):
            return

        match maintenance_rule.work_order_type:
            case WorkOrderType.maintenance:
                if maintenance_rule.begin_at <= max_datetime:
                    maintenance_rule.materialize_virtual_work_order(
                        recurrence_at=maintenance_rule.begin_at
                    )
            case WorkOrderType.incident:
                maintenance_rule.materialize_virtual_work_order(
                    recurrence_at=maintenance_rule.begin_at
                )

    if isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule):
        begin_at = maintenance_rule.begin_at
        if maintenance_rule.end_rule is None:
            while begin_at <= max_datetime:
                if not command.force and not _should_trigger(events, begin_at):
                    continue

                maintenance_rule.materialize_virtual_work_order(recurrence_at=begin_at)
                begin_at += maintenance_rule.recurrence_rule.delta
            return

        if isinstance(maintenance_rule.end_rule, UntilEndRule):
            while begin_at <= min(maintenance_rule.end_rule.end_at, max_datetime):
                if not command.force and not _should_trigger(events, begin_at):
                    continue

                maintenance_rule.materialize_virtual_work_order(recurrence_at=begin_at)
                begin_at += maintenance_rule.recurrence_rule.delta
            return

        if isinstance(maintenance_rule.end_rule, TimesEndRule):
            for _ in range(maintenance_rule.end_rule.times):
                if begin_at > max_datetime:
                    break

                if not command.force and not _should_trigger(events, begin_at):
                    continue

                maintenance_rule.materialize_virtual_work_order(recurrence_at=begin_at)
                begin_at += maintenance_rule.recurrence_rule.delta
            return
