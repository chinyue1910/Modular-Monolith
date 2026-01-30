from src.modules.identity.application import identity_module
from src.modules.iot_infra.domain.events import PlantCreatedEvent
from src.modules.shared.application.providers import CacheProvider

from ...domain.events import UserPermissionChangedEvent
from ...domain.repositories import RoleRepository, UserRepository


@identity_module.register_handler(PlantCreatedEvent)
async def plant_created(
    event: PlantCreatedEvent,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    cache_provider: CacheProvider,
) -> None:
    if (user := await user_repository.get_creator_by_plant_id(event.aggregate_id)) is None:
        return

    users = await user_repository.get_ancestors(user.id, include_self=True)

    PLANT_SETTING_CREATE_PERMISSION = "plant_setting:create_plant"

    for user in users:
        roles = await role_repository.get_by_user_id(user.id)
        roles_having_permission = [
            role
            for role in roles
            if role.active and role.has_permission(PLANT_SETTING_CREATE_PERMISSION)
        ]
        for role in roles_having_permission:
            role.assign_scope(
                active=role.active,
                permissions=role.scope.permissions,
                plant_ids=[plant.id for plant in role.scope.plants] + [event.aggregate_id],
                scada_ids=[scada.id for scada in role.scope.scadas],
                trigger_event=False,
            )

        if len(roles_having_permission) > 0:
            cache_provider.delete(f"user:{user.account}:permissions")
            user.register_event(
                UserPermissionChangedEvent(
                    aggregate_id=user.id,
                    aggregate_type=user.__class__.__name__,
                    event_type=UserPermissionChangedEvent.__name__,
                    message=f"案場 {event.aggregate_id} 已新增",
                )
            )

    await role_repository.persist_all()
