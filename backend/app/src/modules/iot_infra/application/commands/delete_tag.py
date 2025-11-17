from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import TagRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteTagCommand(Command):
    tag_id: GenericUUID = field(metadata={"description": "The ID of the tag to be deleted"})


@iot_infra_module.add(DeleteTagCommand)
async def delete_tag(
    command: DeleteTagCommand,
    tag_repository: TagRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    tag = await access_policy_service.can_access_tag(
        tag_id=command.tag_id, current_user_id=current_user.id
    )
    await tag_repository.remove(tag)
