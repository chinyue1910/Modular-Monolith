from src.modules.identity.application import identity_module
from src.modules.shared.application.providers import CacheProvider

from ...domain.events import RoleDeletedEvent, UserPermissionChangedEvent
from ...domain.repositories import RoleRepository, UserRepository


@identity_module.register_handler(RoleDeletedEvent)
async def role_deleted(
    event: RoleDeletedEvent,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    cache_provider: CacheProvider,
):
    users = await user_repository.get_by_role_id(event.aggregate_id)
    for user in users:
        roles = await role_repository.get_by_user_id(user.id)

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

        descendants = await user_repository.get_descendants(
            user.id, include_self=True, skip_filter=True
        )
        for descendant in descendants:
            created_roles = await role_repository.get_by_creator_id(descendant.id)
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
                role.assign_scope(permissions=permissions, plant_ids=plant_ids, scada_ids=scada_ids)
                if len(permissions) != len(role.scope.permissions) or len(plant_ids) != len(
                    role.scope.plants
                ):
                    cache_provider.delete(f"user:{descendant.account}:permissions")
                    descendant.register_event(
                        UserPermissionChangedEvent(
                            aggregate_id=descendant.id,
                            aggregate_type=descendant.__class__.__name__,
                            event_type=UserPermissionChangedEvent.__name__,
                            message=f"角色 {event.aggregate_id} 已刪除",
                        )
                    )

    await role_repository.persist_all()
