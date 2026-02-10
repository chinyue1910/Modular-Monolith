from dataclasses import dataclass, field

from src.modules.shared.application.providers import StorageProvider
from src.modules.shared.domain.value_objects import FileObject
from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ...domain.value_objects import WorkOrderStatus


@dataclass(kw_only=True)
class UploadWorkOrderImageCommand(Command):
    work_order_id: GenericUUID = field(metadata={"description": "The ID of the work order"})
    image_id: GenericUUID = field(metadata={"description": "The ID of the image"})
    file: FileObject = field(metadata={"description": "The image file to be uploaded"})


@work_order_module.register_handler(UploadWorkOrderImageCommand)
async def upload_work_order_image(
    command: UploadWorkOrderImageCommand,
    storage_provider: StorageProvider,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
):
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id,
        current_user_id=current_user.id,
    )

    if work_order.status == WorkOrderStatus.scheduled:
        raise ApplicationException("排程中的工單不允許上傳圖片")

    storage_provider.upload_file(
        bucket="work_order",
        object_name=f"{work_order.id}/{command.image_id}",
        file=command.file,
    )
