from dataclasses import dataclass, field

from src.modules.identity.application import identity_module
from src.modules.authentication.application.providers import OAuth2Provider, OtpProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import User
from ...domain.repositories import UserRepository, RoleRepository


@dataclass
class CreateUserCommand(Command):
    account: str
    name: str
    email: str
    password: str
    tenant_id: GenericUUID | None = None
    role_ids: list[GenericUUID] = field(default_factory=list)


@identity_module.handler(CreateUserCommand)
async def create_user(
    command: CreateUserCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    otp_provider: OtpProvider,
    oauth2_provider: OAuth2Provider,
):
    existing_user = await user_repository.get_by_account(command.account, skip_filter=True)
    if existing_user:
        raise ApplicationException("使用者帳號已存在。", 400)

    current_user = await oauth2_provider.get_current_user()
    command.tenant_id = current_user.tenant.id if current_user.tenant else command.tenant_id
    if command.tenant_id is None:
        raise ApplicationException("租戶 ID 不能為空。", 400)

    created_roles = await role_repository.get_by_creator_id(current_user.id)
    if not set(command.role_ids).issubset({created_role.id for created_role in created_roles}):
        raise ApplicationException("包含無權限指派的角色。", 400)

    user = User.create(
        account=command.account,
        name=command.name,
        email=command.email,
        two_factor=otp_provider.create_secret(),
        password=command.password,
        tenant_id=command.tenant_id,
        role_ids=command.role_ids,
        created_by_id=current_user.id,
    )

    await user_repository.add(user)
