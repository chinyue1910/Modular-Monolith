from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import StorageProvider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.domain.value_objects import FileObject
from ...domain.services import AccessPolicyService
from src.modules.authentication.application.providers import OAuth2Provider


@dataclass(kw_only=True)
class UploadWorkOrderImageCommand(Command):
    image_id: GenericUUID = field(metadata={"description": "The ID of the image"})
    work_order_id: GenericUUID = field(metadata={"description": "The ID of the work order"})
    file: FileObject = field(metadata={"description": "The image file to be uploaded"})


@iot_infra_module.add_command_handler(UploadWorkOrderImageCommand)
async def upload_work_order_image(
    command: UploadWorkOrderImageCommand,
    storage_provider: StorageProvider,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
):
    current_user = await oauth2_provider.get_current_user()
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=command.work_order_id, current_user_id=current_user.id
    )
    work_order.upload_image(image_id=command.image_id)
    storage_provider.upload_file(
        bucket="work_order",
        object_name=f"{command.work_order_id}/{command.image_id}",
        file=command.file,
    )
