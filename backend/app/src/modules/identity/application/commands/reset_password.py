import re
from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider, PasswordProvider
from src.modules.identity.application import identity_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import UserRepository
from ...domain.services import AccessPolicyService


@dataclass
class ResetPasswordCommand(Command):
    user_id: GenericUUID = field(
        metadata={"description": "The ID of the user to reset password for"}
    )
    new_password: str = field(metadata={"description": "The new password for the user"})

    def __post_init__(self):
        if re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", self.new_password) is None:
            raise ApplicationException("新密碼必須至少包含8個字元，且包含字母和數字。", 400)


@identity_module.add_command_handler(ResetPasswordCommand)
async def reset_password(
    command: ResetPasswordCommand,
    password_provider: PasswordProvider,
    user_repository: UserRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=command.user_id, current_user_id=current_user.id
    )
    user.change_password(password_provider.hash_password(command.new_password))
    await user_repository.persist(user)
