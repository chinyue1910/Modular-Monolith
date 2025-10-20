from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import UnitOfWorkProvider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import UserRepository
from ...domain.services import UserHierarchyService
from ..providers import CurrentUserProvider, PasswordProvider


@dataclass
class ResetPasswordCommand(Command):
    user_id: GenericUUID
    new_password: str


@authentication_module.handler(ResetPasswordCommand)
async def reset_password(
    command: ResetPasswordCommand,
    password_provider: PasswordProvider,
    user_repository: UserRepository,
    current_user_provider: CurrentUserProvider,
    uow_provider: UnitOfWorkProvider,
    user_hierarchy_service: UserHierarchyService,
):
    current_user = await current_user_provider.get_current_user()
    user = await user_hierarchy_service.is_descendant(
        user_id=command.user_id, current_user_id=current_user.id
    )
    user.change_password(password_provider.hash_password(command.new_password))
    await user_repository.persist(user)
    await uow_provider.commit()
