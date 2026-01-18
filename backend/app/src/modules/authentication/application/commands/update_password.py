import re
from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import PasswordProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import UserRepository


@dataclass
class UpdatePasswordCommand(Command):
    old_password: str = field(metadata={"description": "The user's current password"})
    new_password: str = field(metadata={"description": "The user's new password"})

    def __post_init__(self):
        if self.old_password == self.new_password:
            raise ApplicationException("新密碼不可與舊密碼相同。", 400)

        if re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", self.new_password) is None:
            raise ApplicationException("新密碼必須至少包含8個字元，且包含字母和數字。", 400)


@authentication_module.register_handler(UpdatePasswordCommand)
async def update_password(
    command: UpdatePasswordCommand,
    password_provider: PasswordProvider,
    user_repository: UserRepository,
    current_user: CurrentUser,
):
    if (user := await user_repository.get_by_id(current_user.id)) is None:
        raise NotFoundException("當前使用者不存在。", 404)

    if not password_provider.verify_password(
        plain_password=command.old_password, hashed_password=user.password
    ):
        raise ApplicationException("舊密碼錯誤", 403)

    user.change_password(password_provider.hash_password(command.new_password))
    await user_repository.persist(user)
