from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import UnitOfWorkProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import User
from ...domain.services import UserHierarchyService
from ...domain.repositories import UserRepository
from ..providers import CurrentUserProvider, OtpProvider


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
    current_user_provider: CurrentUserProvider,
    uow_provider: UnitOfWorkProvider,
    user_hierarchy_service: UserHierarchyService,
):
    existing_user = await user_repository.get_by_account(command.account, skip_filter=True)
    if existing_user:
        raise ApplicationException(message="使用者帳號已存在。", status_code=400)

    current_user = await current_user_provider.get_current_user()
    command.tenant_id = current_user.tenant_id or command.tenant_id
    if command.tenant_id is None:
        raise ApplicationException(message="租戶 ID 不能為空。", status_code=400)

    user = User.create(
        account=command.account,
        name=command.name,
        email=command.email,
        two_factor=otp_provider.create_secret(),
        password=command.password,
        tenant_id=command.tenant_id,
        role_ids=command.role_ids,
    )

    await user_hierarchy_service.assign_role(user_id=user.id, role_ids=command.role_ids)

    await user_repository.add(user)
    await uow_provider.commit()
