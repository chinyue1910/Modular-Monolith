from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.events import PermissionChangedEvent
from ...domain.repositories import UserRepository, RoleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import AlarmLevel


@dataclass
class UpdateUserCommand(Command):
    user_id: GenericUUID
    name: str
    email: str
    alarm_level: AlarmLevel | None = None
    role_ids: list[GenericUUID] = field(default_factory=list)


@authentication_module.handler(UpdateUserCommand)
async def update_user(
    command: UpdateUserCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=command.user_id, current_user_id=current_user.id
    )
    created_roles = (
        await role_repository.get_by_creator_id(user.created_by_id) if user.created_by_id else []
    )

    user.change_profile(command.name, command.email)
    user.change_alarm_level(command.alarm_level)
    user.assign_roles(
        role_ids=command.role_ids,
        created_role_ids=[role.id for role in created_roles],
    )
    user.register_event(PermissionChangedEvent(user_id=user.id))
    await user_repository.persist(user)