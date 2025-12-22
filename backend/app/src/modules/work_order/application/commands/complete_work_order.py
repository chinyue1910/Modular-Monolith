from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.shared.application.providers import StorageProvider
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
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})


@work_order_module.add_command_handler(CompleteWorkOrderCommand)
async def complete_work_order(
    command: CompleteWorkOrderCommand,
    instant_cache_service: InstantCacheService,
    oauth2_provider: OAuth2Provider,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
    storage_provider: StorageProvider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    if await instant_cache_service.is_cached(
        work_order_id=command.work_order_id, current_user_id=current_user.id
    ):
        work_order = await instant_cache_service.materialized(
            cache_work_order_id=command.work_order_id, current_user_id=current_user.id
        )
        command.work_order_id = work_order.id

    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=current_user.id,
    )

    if command.picture_ids:
        for picture_id in command.picture_ids:
            if not storage_provider.check_file_exists(
                bucket="work_order", file_path=f"{command.work_order_id}/{picture_id}"
            ):
                raise ValueError("picture_id not found")

    work_order.complete(remark=command.remark, picture_ids=command.picture_ids)
    await work_order_repository.persist(work_order)
