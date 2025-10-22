from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import UnitOfWorkProvider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.events import UserHierarchyPermissionsUpdatedEvent
from ...domain.repositories import UserRepository
from ...domain.services import AccessPolicyService, UserRoleAssignmentService
from ...domain.value_objects import AlarmLevel
from ..providers import OAuth2Provider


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
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    user_role_assignment_service: UserRoleAssignmentService,
    uow_provider: UnitOfWorkProvider,
):
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=command.user_id, current_user_id=current_user.id
    )
    user = await user_role_assignment_service.assign_roles(
        user_id=user.id, role_ids=command.role_ids
    )

    user.email = command.email
    user.name = command.name
    user.alarm_level = command.alarm_level
    user.register_event(UserHierarchyPermissionsUpdatedEvent(user_id=user.id))
    await user_repository.persist(user)
    await uow_provider.commit()
