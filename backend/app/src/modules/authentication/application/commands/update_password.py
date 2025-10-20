from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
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
):
    current_user = await user_repository.get_by_id(command.current_user_id)

    if not password_provider.verify_password(
        plain_password=command.old_password, hashed_password=current_user.password
    ):
        raise ApplicationException(message="舊密碼錯誤", status_code=403)

    current_user.password = password_provider.hash_password(command.new_password)
    await user_repository.persist(current_user)
