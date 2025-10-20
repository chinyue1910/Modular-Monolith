from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.application.providers import UnitOfWorkProvider

from ...domain.events import UserHierarchyPermissionsUpdatedEvent
from ...domain.repositories import UserRepository
from ...domain.services import UserHierarchyService
from ...domain.value_objects import AlarmLevel
from ..providers import CurrentUserProvider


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
    current_user_provider: CurrentUserProvider,
    user_hierarchy_service: UserHierarchyService,
    uow_provider: UnitOfWorkProvider,
):
    current_user = await current_user_provider.get_current_user()
    user = await user_hierarchy_service.is_descendant(
        user_id=command.user_id, current_user_id=current_user.id
    )
    user = await user_hierarchy_service.assign_role(user_id=user.id, role_ids=command.role_ids)

    user.email = command.email
    user.name = command.name
    user.alarm_level = command.alarm_level
    user.register_event(UserHierarchyPermissionsUpdatedEvent(user_id=user.id))
    await user_repository.persist(user)
    await uow_provider.commit()
