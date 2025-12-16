from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.events import RoleDeletedEvent
from ...domain.repositories import RoleRepository
from ...domain.services import AccessPolicyService
from src.modules.identity.application import identity_module
from src.modules.shared.application.providers import EventBus


@dataclass
class DeleteRoleCommand(Command):
    role_id: GenericUUID = field(metadata={"description": "The ID of the role to delete"})


@identity_module.add_command_handler(DeleteRoleCommand)
async def delete_role(
    command: DeleteRoleCommand,
    role_repository: RoleRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    event_bus: EventBus,
):
    current_user = await oauth2_provider.get_current_user()
    role = await access_policy_service.can_access_role(
        role_id=command.role_id, current_user_id=current_user.id
    )

    await role_repository.remove(role)
    await event_bus.publish_event(
        RoleDeletedEvent(
            aggregate_id=role.id,
            aggregate_type=role.__class__.__name__,
            event_type=RoleDeletedEvent.__name__,
        )
    )
