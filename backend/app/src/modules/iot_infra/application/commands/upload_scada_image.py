from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import StorageProvider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.domain.value_objects import FileObject

from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UploadScadaImageCommand(Command):
    scada_id: GenericUUID = field(metadata={"description": "The ID of the SCADA system"})
    image_id: str = field(metadata={"description": "The ID of the image to be uploaded"})
    file: FileObject = field(metadata={"description": "The image file to be uploaded"})


@iot_infra_module.add_command_handler(UploadScadaImageCommand)
async def upload_scada_image(
    command: UploadScadaImageCommand,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
    storage_provider: StorageProvider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    scada = await access_policy_service.can_access_scada(
        scada_id=command.scada_id, current_user_id=current_user.id
    )
    storage_provider.upload_file(
        bucket="scada", object_name=f"{scada.id}/{command.image_id}", file=command.file
    )
