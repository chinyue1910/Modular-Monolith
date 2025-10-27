from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import User
from ...domain.repositories import UserRepository
from ..providers import OtpProvider


@dataclass
class CreateUserCommand(Command):
    account: str
    name: str
    email: str
    password: str
    tenant_id: GenericUUID | None = None
    role_ids: list[GenericUUID] = field(default_factory=list)


@authentication_module.handler(CreateUserCommand)
async def create_user(
    command: CreateUserCommand,
    user_repository: UserRepository,
    otp_provider: OtpProvider,
    oauth2_provider: OAuth2Provider,
):
    existing_user = await user_repository.get_by_account(command.account, skip_filter=True)
    if existing_user:
        raise ApplicationException("使用者帳號已存在。", 400)

    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    if current_user is None:
        raise ApplicationException("當前使用者不存在。", 404)

    command.tenant_id = current_user.tenant_id or command.tenant_id
    if command.tenant_id is None:
        raise ApplicationException("租戶 ID 不能為空。", 400)

    user = User.create(
        account=command.account,
        name=command.name,
        email=command.email,
        two_factor=otp_provider.create_secret(),
        password=command.password,
        tenant_id=command.tenant_id,
    )
    user.assign_roles(
        role_ids=command.role_ids, created_role_ids=current_user.created_role_ids
    )

    await user_repository.add(user)
