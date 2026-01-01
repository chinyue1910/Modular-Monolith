from dataclasses import dataclass, field

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CancelWorkOrderCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})
    message: str | None = field(default=None, metadata={"description": "取消原因"})


@work_order_module.add_command_handler(CancelWorkOrderCommand)
async def cancel_work_order(
    command: CancelWorkOrderCommand,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
) -> None:
    assert command.trigger_by_id is not None
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=command.trigger_by_id,
        materialized=True,
    )

    work_order.cancel(message=command.message)
    await work_order_repository.persist(work_order)
