from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService
from ..services import InstantCacheService


@dataclass(kw_only=True)
class CompleteWorkOrderCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})
    remark: str | None = field(default=None, metadata={"description": "備註"})


@work_order_module.add_command_handler(CompleteWorkOrderCommand)
async def complete_work_order(
    command: CompleteWorkOrderCommand,
    instant_cache_service: InstantCacheService,
    oauth2_provider: OAuth2Provider,
    work_order_repository: WorkOrderRepository,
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

    work_order.complete(remark=command.remark)
    await work_order_repository.persist(work_order)
