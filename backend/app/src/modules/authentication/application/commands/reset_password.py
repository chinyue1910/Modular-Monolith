from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import UnitOfWorkProvider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import UserRepository
from ...domain.services import AccessPolicyService
from ..providers import OAuth2Provider, PasswordProvider


@dataclass
class ResetPasswordCommand(Command):
    user_id: GenericUUID
    new_password: str


@authentication_module.handler(ResetPasswordCommand)
async def reset_password(
    command: ResetPasswordCommand,
    password_provider: PasswordProvider,
    user_repository: UserRepository,
    oauth2_provider: OAuth2Provider,
    uow_provider: UnitOfWorkProvider,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=command.user_id, current_user_id=current_user.id
    )
    user.change_password(password_provider.hash_password(command.new_password))
    await user_repository.persist(user)
    await uow_provider.commit()
