from dataclasses import dataclass

from src.modules.shared.application.providers import EventBusProvider
from src.modules.shared.domain.value_objects import RoleId, UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.events import UserHierarchyPermissionsUpdatedEvent
from ...domain.repositories import RoleRepository, UserRepository


@dataclass
class DeleteRoleCommand(Command):
    role_id: RoleId
    current_user_id: UserId


async def delete_role(
    command: DeleteRoleCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    event_bus: EventBusProvider,
):
    roles = await role_repository.get_by_creator_id(command.current_user_id)
    role = next((role for role in roles if role.id == command.role_id), None)
    if not role:
        raise ApplicationException(message="找不到角色。", status_code=404)

    for user in await user_repository.get_by_role_id(role.id):
        event_bus.publish_event(UserHierarchyPermissionsUpdatedEvent(user_id=user.id))
    await role_repository.remove(role)
