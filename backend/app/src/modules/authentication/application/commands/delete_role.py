from dataclasses import dataclass

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.application.commands import Command
from src.modules.shared.application.providers import OAuth2Provider, UnitOfWorkProvider

from ...domain.repositories import RoleRepository, UserRepository
from ...domain.services import AccessPolicyService
from ...domain.events import RoleDeletedEvent


@dataclass
class DeleteRoleCommand(Command):
    role_id: GenericUUID


async def delete_role(
    command: DeleteRoleCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    uow_provider: UnitOfWorkProvider,
):
    current_user = await oauth2_provider.get_current_user()
    role = await access_policy_service.can_access_role(
        role_id=command.role_id, current_user_id=current_user.id
    )
    for user in await user_repository.get_by_role_id(role.id):
        user.register_event(RoleDeletedEvent(user_id=user.id))
    await role_repository.remove(role)
    await uow_provider.commit()
