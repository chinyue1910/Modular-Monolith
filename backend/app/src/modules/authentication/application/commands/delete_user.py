from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import UnitOfWorkProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import RoleRepository, UserRepository
from ...domain.services import UserHierarchyService
from ..providers import CurrentUserProvider


@dataclass
class DeleteUserCommand(Command):
    user_id: GenericUUID


@authentication_module.handler(DeleteUserCommand)
async def delete_user(
    command: DeleteUserCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    user_hierarchy_service: UserHierarchyService,
    current_user_provider: CurrentUserProvider,
    uow_provider: UnitOfWorkProvider,
):
    async with uow_provider as uow:
        current_user = await current_user_provider.get_current_user()
        user = await user_hierarchy_service.is_descendant(
            user_id=command.user_id, current_user_id=current_user.id
        )
        if user.created_by_id == current_user.id and current_user.is_root:
            raise ApplicationException(message="無法刪除管理者。", status_code=400)

        children = await user_repository.get_by_creator_id(user.id)
        for child in children:
            child.created_by_id = user.created_by_id
        await user_repository.persist_all()

        created_roles = await role_repository.get_by_creator_id(user.id)
        for role in created_roles:
            role.created_by_id = user.created_by_id
        await role_repository.persist_all()

        await user_repository.remove(user)
        await uow.commit()
