from dataclasses import dataclass, field

from src.modules.shared.application.providers import StorageProvider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CompleteWorkOrderCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})


@work_order_module.add_command_handler(CompleteWorkOrderCommand)
async def complete_work_order(
    command: CompleteWorkOrderCommand,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
    storage_provider: StorageProvider,
) -> None:
    assert command.trigger_by_id is not None
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=command.trigger_by_id,
        materialized=True,
    )

    if command.picture_ids:
        for picture_id in command.picture_ids:
            if not storage_provider.check_file_exists(
                bucket="work_order", file_path=f"{work_order.id}/{picture_id}"
            ):
                raise ValueError("picture_id not found")

    work_order.complete(remark=command.remark, picture_ids=command.picture_ids)
    await work_order_repository.persist(work_order)
