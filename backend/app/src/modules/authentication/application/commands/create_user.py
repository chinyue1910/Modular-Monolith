from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import RoleId, TenantId, UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.events import UserCreatedEvent
from ...domain.factories import UserFactory
from ...domain.repositories import UserRepository


@dataclass
class CreateUserCommand(Command):
    account: str
    name: str
    email: str
    password: str
    tenant_id: TenantId | None = None
    role_ids: list[RoleId] = field(default_factory=list)
    current_user_id: UserId


async def create_user(
    command: CreateUserCommand,
    user_repository: UserRepository,
    user_factory: UserFactory,
):
    existing_user = await user_repository.get_by_account(command.account, skip_filter=True)
    if existing_user:
        raise ApplicationException(message="使用者帳號已存在。", status_code=400)

    current_user = await user_repository.get_by_id(command.current_user_id)
    command.tenant_id = current_user.tenant_id or command.tenant_id
    if command.tenant_id is None:
        raise ApplicationException(message="租戶 ID 不能為空。", status_code=400)

    if not set(command.role_ids).issubset(
        {created_role_id for created_role_id in current_user.created_role_ids}
    ):
        raise ApplicationException(message="無權限為該帳號分配角色。", status_code=403)

    user = user_factory.create(
        account=command.account,
        name=command.name,
        email=command.email,
        password=command.password,
        tenant_id=command.tenant_id,
        role_ids=command.role_ids,
    )
    user.register_event(UserCreatedEvent(user_id=user.id, email=user.email))
    await user_repository.add(user)
