from dataclasses import dataclass


from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import PasswordProvider


@dataclass
class ResetPasswordCommand(Command):
    user_id: UserId
    new_password: str
    current_user_id: UserId



async def reset_password(
    command: ResetPasswordCommand,
    password_provider: PasswordProvider,
    user_repository: UserRepository,
):
    descendants = await user_repository.get_descendants(command.current_user_id)
    user = next(
        (descendant for descendant in descendants if descendant.id == command.user_id), None
    )
    if user is None:
        raise ApplicationException(message="無權限查看該使用者的資訊", status_code=403)

    user.password = password_provider.hash_password(command.new_password)
    await user_repository.persist(user)
