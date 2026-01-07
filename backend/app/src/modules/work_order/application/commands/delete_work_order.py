from dataclasses import dataclass, field

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.rules import OnlyIncidentWorkOrderCanBeDeletedRule
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class DeleteWorkOrderCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})


@work_order_module.add_command_handler(DeleteWorkOrderCommand)
async def delete_work_order(
    command: DeleteWorkOrderCommand,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    assert command.trigger_by_id is not None
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=command.trigger_by_id,
        materialized=True,
    )

    work_order.check_rule(OnlyIncidentWorkOrderCanBeDeletedRule(work_order=work_order))
    await work_order_repository.remove(work_order)
