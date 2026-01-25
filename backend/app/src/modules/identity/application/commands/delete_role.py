from collections.abc import Awaitable
from dataclasses import dataclass, field
from typing import Callable

from src.modules.identity.application import identity_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.events import RoleDeletedEvent
from ...domain.repositories import RoleRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteRoleCommand(Command):
    role_id: GenericUUID = field(metadata={"description": "The ID of the role to delete"})


@identity_module.register_handler(DeleteRoleCommand)
async def delete_role(
    command: DeleteRoleCommand,
    role_repository: RoleRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
    publish_event: Callable[[DomainEvent], Awaitable[None]],
):
    role = await access_policy_service.can_access_role(
        role_id=command.role_id, current_user_id=current_user.id
    )

    await role_repository.remove(role)
    await publish_event(
        RoleDeletedEvent(
            aggregate_id=role.id,
            aggregate_type=role.__class__.__name__,
            event_type=RoleDeletedEvent.__name__,
        )
    )
