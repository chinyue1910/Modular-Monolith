import re
from dataclasses import dataclass, field

from src.modules.authentication.application.providers import (
    OAuth2Provider,
    OtpProvider,
    PasswordProvider,
)
from src.modules.identity.application import identity_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import User
from ...domain.repositories import RoleRepository, UserRepository


@dataclass
class CreateUserCommand(Command):
    account: str = field(metadata={"description": "The account of the user"})
    name: str = field(metadata={"description": "The name of the user"})
    email: str = field(metadata={"description": "The email of the user"})
    password: str = field(metadata={"description": "The password of the user"})
    role_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "List of role IDs"}
    )

    def __post_init__(self):
        if re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", self.password) is None:
            raise ApplicationException("密碼必須至少包含8個字元，且包含字母和數字。", 400)

        if re.fullmatch(r"[^@]+@[^@]+\.[^@]+", self.email) is None:
            raise ApplicationException("電子郵件格式不正確。", 400)


@identity_module.add_command_handler(CreateUserCommand)
async def create_user(
    command: CreateUserCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    password_provider: PasswordProvider,
    otp_provider: OtpProvider,
    oauth2_provider: OAuth2Provider,
):
    existing_user = await user_repository.get_by_account(command.account, skip_filter=True)
    if existing_user:
        raise ApplicationException("使用者帳號已存在。", 400)

    current_user = await oauth2_provider.get_current_user()

    created_roles = await role_repository.get_by_creator_id(current_user.id)
    if set(command.role_ids) - {created_role.id for created_role in created_roles}:
        raise ApplicationException("包含無權限指派的角色。", 400)

    user = User.create(
        account=command.account,
        name=command.name,
        email=command.email,
        two_factor=otp_provider.create_secret(),
        password=password_provider.hash_password(command.password),
        role_ids=command.role_ids,
        created_by_id=current_user.id,
    )

    await user_repository.add(user)
