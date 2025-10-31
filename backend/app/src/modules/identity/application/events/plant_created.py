from src.modules.iot_infra.domain.events import PlantCreatedEvent
from src.modules.identity.application import identity_module

from ...domain.events import PermissionChangedEvent
from ...domain.repositories import UserRepository, RoleRepository


@identity_module.handler(PlantCreatedEvent)
async def plant_created(
    event: PlantCreatedEvent, user_repository: UserRepository, role_repository: RoleRepository
) -> None:
    users = await user_repository.get_ancestors(event.created_by_id, include_self=True)

    PLANT_SETTING_CREATE_PERMISSION = "plant_setting:create_plant"

    for user in users:
        roles = await role_repository.get_by_user_id(user.id)
        roles_having_permission = [
            role for role in roles if role.has_permission(PLANT_SETTING_CREATE_PERMISSION)
        ]
        for role in roles_having_permission:
            role.attach_plant(event.plant_id)

        if len(roles_having_permission) > 0:
            user.register_event(PermissionChangedEvent(user_id=user.id))

    await role_repository.persist_all()
