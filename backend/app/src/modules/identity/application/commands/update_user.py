import re
from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.identity.application import identity_module
from src.modules.shared.application.providers import CacheProvider
from src.modules.notification.application.providers import NotifyProvider
from src.modules.shared.domain.value_objects import PermissionMessage
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import RoleRepository, UserRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import AlarmLevel


@dataclass
class UpdateUserCommand(Command):
    user_id: GenericUUID = field(metadata={"description": "The ID of the user to update"})
    name: str = field(metadata={"description": "The name of the user"})
    email: str = field(metadata={"description": "The email of the user"})
    alarm_level: AlarmLevel | None = field(
        default=None, metadata={"description": "The alarm level of the user"}
    )
    role_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "List of role IDs"}
    )

    def __post_init__(self):
        if re.fullmatch(r"[^@]+@[^@]+\.[^@]+", self.email) is None:
            raise ApplicationException("電子郵件格式不正確。", 400)


@identity_module.add_command_handler(UpdateUserCommand)
async def update_user(
    command: UpdateUserCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    cache_provider: CacheProvider,
    notify_provider: NotifyProvider,
):
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=command.user_id, current_user_id=current_user.id
    )
    created_roles = (
        await role_repository.get_by_creator_id(user.created_by_id) if user.created_by_id else []
    )
    if set(command.role_ids) - {created_role.id for created_role in created_roles}:
        raise ApplicationException("包含無權限指派的角色。", 400)

    user.change_profile(command.name, command.email)
    user.change_alarm_level(command.alarm_level)
    user.assign_roles(role_ids=command.role_ids)
    cache_provider.delete(f"user:{user.account}:permissions")
    await notify_provider.send_personal_message(account=user.account, message=PermissionMessage())
    await user_repository.persist(user)
