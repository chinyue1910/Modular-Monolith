from src.modules.identity.application import identity_module
from src.modules.shared.application.providers import CacheProvider

from ...domain.events import RoleUpdatedEvent, UserPermissionChangedEvent
from ...domain.repositories import RoleRepository, UserRepository


@identity_module.register_handler(RoleUpdatedEvent)
async def role_updated(
    event: RoleUpdatedEvent,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    cache_provider: CacheProvider,
):
    users = await user_repository.get_by_role_id(event.aggregate_id)
    for user in users:
        roles = await role_repository.get_by_user_id(user.id)

        original_permissions = {
            permission
            for role in roles
            if role.id != event.aggregate_id and role.active
            for permission in role.scope.permissions
        }
        original_plant_ids = {
            plant.id
            for role in roles
            if role.id != event.aggregate_id and role.active
            for plant in role.scope.plants
        }
        if event.original_active:
            original_permissions.update(event.original_scope.permissions)
            original_plant_ids.update({plant.id for plant in event.original_scope.plants})

        allow_permissions = {
            permission for role in roles if role.active for permission in role.scope.permissions
        }
        allow_plant_ids = {plant.id for role in roles if role.active for plant in role.scope.plants}
        allow_scada_ids = {
            scada.id
            for role in roles
            if role.active
            for scada in role.scope.scadas
            if scada.plant_id in allow_plant_ids
        }

        if original_permissions != allow_permissions or original_plant_ids != allow_plant_ids:
            cache_provider.delete(f"user:{user.account}:permissions")
            user.register_event(
                UserPermissionChangedEvent(
                    aggregate_id=user.id,
                    aggregate_type=user.__class__.__name__,
                    event_type=UserPermissionChangedEvent.__name__,
                    message=f"角色 {event.aggregate_id} 已更新",
                )
            )

            created_roles = await role_repository.get_by_creator_id(user.id)
            for role in created_roles:
                permissions = [
                    permission
                    for permission in role.scope.permissions
                    if permission in allow_permissions
                ]
                plant_ids = [plant.id for plant in role.scope.plants if plant.id in allow_plant_ids]
                scada_ids = [
                    scada.id
                    for scada in role.scope.scadas
                    if scada.id in allow_scada_ids and scada.plant_id in plant_ids
                ]
                role.assign_scope(
                    active=role.active,
                    permissions=permissions,
                    plant_ids=plant_ids,
                    scada_ids=scada_ids,
                )

    await role_repository.persist_all()
