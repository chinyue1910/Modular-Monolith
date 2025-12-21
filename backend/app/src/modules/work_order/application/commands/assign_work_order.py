from dataclasses import dataclass, field
from datetime import datetime

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService
from ..services import InstantCacheService


@dataclass(kw_only=True)
class AssignWorkOrderCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})
    expect_completed_at: datetime | None = field(metadata={"description": "預計完成時間"})
    assignee: str | None = field(metadata={"description": "受派人"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    def __post_init__(self):
        if self.expect_completed_at and self.expect_completed_at < datetime.now():
            raise ValueError("expect_completed_time cannot be in the past")


@work_order_module.add_command_handler(AssignWorkOrderCommand)
async def assign_work_order(
    command: AssignWorkOrderCommand,
    oauth2_provider: OAuth2Provider,
    work_order_repository: WorkOrderRepository,
    instant_cache_service: InstantCacheService,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    if await instant_cache_service.is_cached(
        work_order_id=command.work_order_id, current_user_id=current_user.id
    ):
        work_order = await instant_cache_service.materialized(command.work_order_id)
        command.work_order_id = work_order.id

    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=current_user.id,
    )

    work_order.assign(
        assignee=command.assignee,
        expect_completed_at=command.expect_completed_at,
        remark=command.remark,
    )
    await work_order_repository.persist(work_order)
