from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import PasswordProvider


@dataclass
class UpdatePasswordCommand(Command):
    old_password: str
    new_password: str


@authentication_module.handler(UpdatePasswordCommand)
async def update_password(
    command: UpdatePasswordCommand,
    password_provider: PasswordProvider,
    user_repository: UserRepository,
    oauth2_provider: OAuth2Provider,
):
    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    if current_user is None:
        raise ApplicationException("當前使用者不存在。", 404)

    if not password_provider.verify_password(
        plain_password=command.old_password, hashed_password=current_user.password
    ):
        raise ApplicationException("舊密碼錯誤", 403)

    current_user.change_password(password_provider.hash_password(command.new_password))
    await user_repository.persist(current_user)