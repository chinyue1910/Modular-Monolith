from dataclasses import dataclass, field
from datetime import datetime

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class AssignWorkOrderCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})
    expect_completed_time: datetime | None = field(metadata={"description": "預計完成時間"})
    assignee: str | None = field(metadata={"description": "受派人"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    def __post_init__(self):
        if self.expect_completed_time and self.expect_completed_time < datetime.now():
            raise ValueError("expect_completed_time cannot be in the past")


@work_order_module.add_command_handler(AssignWorkOrderCommand)
async def assign_work_order(
    command: AssignWorkOrderCommand,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
    work_order_repository: WorkOrderRepository,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id, current_user_id=current_user.id
    )
    work_order.assign(
        assignee=command.assignee,
        expect_completed_time=command.expect_completed_time,
        remark=command.remark,
    )
    await work_order_repository.persist(work_order)
