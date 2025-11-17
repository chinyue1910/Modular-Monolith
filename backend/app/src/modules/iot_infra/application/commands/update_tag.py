from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import TagRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateTagCommand(Command):
    tag_id: GenericUUID = field(metadata={"description": "The ID of the tag to be updated"})
    name: str = field(metadata={"description": "The new name of the tag"})
    remark: str | None = field(metadata={"description": "The new remark of the tag"}, default=None)


@iot_infra_module.add(UpdateTagCommand)
async def update_tag(
    command: UpdateTagCommand,
    tag_repository: TagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    tag = await access_policy_service.can_access_tag(command.tag_id, current_user.id)
    tag.rename(command.name)
    tag.update_remark(command.remark)
    await tag_repository.persist(tag)
