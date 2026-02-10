from dataclasses import dataclass, field
from datetime import datetime

from src.modules.shared.application.providers import StorageProvider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class AssignWorkOrderCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})
    expect_completed_at: datetime | None = field(
        default=None, metadata={"description": "預計完成時間"}
    )
    assignee: str | None = field(default=None, metadata={"description": "受派人"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})

    def __post_init__(self):
        if self.expect_completed_at and self.expect_completed_at < datetime.now():
            raise ValueError("expect_completed_time cannot be in the past")


@work_order_module.register_handler(AssignWorkOrderCommand)
async def assign_work_order(
    command: AssignWorkOrderCommand,
    work_order_repository: WorkOrderRepository,
    access_policy_service: AccessPolicyService,
    storage_provider: StorageProvider,
    current_user: CurrentUser,
) -> None:
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=current_user.id,
    )

    if command.picture_ids:
        for picture_id in command.picture_ids:
            if not storage_provider.check_file_exists(
                bucket="work_order", file_path=f"{work_order.id}/{picture_id}"
            ):
                raise ApplicationException("picture_id not found")

    work_order.assign(
        assignee=command.assignee,
        expect_completed_at=command.expect_completed_at,
        remark=command.remark,
        picture_ids=command.picture_ids,
    )
    await work_order_repository.persist(work_order)
