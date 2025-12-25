from dataclasses import dataclass, field

from src.modules.identity.application import identity_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import UserRepository, RoleRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteUserCommand(Command):
    user_id: GenericUUID = field(metadata={"description": "The ID of the user to delete"})


@identity_module.add_command_handler(DeleteUserCommand)
async def delete_user(
    command: DeleteUserCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    access_policy_service: AccessPolicyService,
):
    assert command.trigger_by_id is not None

    user = await access_policy_service.can_access_user(
        user_id=command.user_id, current_user_id=command.trigger_by_id
    )

    if user.created_by_id is None:
        raise ApplicationException("無法刪除管理者。", 400)

    children = await user_repository.get_by_creator_id(user.id)
    for child in children:
        child.created_by_id = user.created_by_id
    await user_repository.persist_all()

    role_children = await role_repository.get_by_creator_id(user.id)
    for role_child in role_children:
        role_child.created_by_id = user.created_by_id
    await role_repository.persist_all()

    await user_repository.remove(user)
