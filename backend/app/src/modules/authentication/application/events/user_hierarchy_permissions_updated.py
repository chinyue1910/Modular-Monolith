from collections import defaultdict


from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.domain.value_objects import ScadaPermission
from src.modules.authentication.application import authentication_module

from ...domain.entities import Scada
from ...domain.events import PermissionChangedEvent, UserHierarchyPermissionsUpdatedEvent
from ...domain.repositories import RoleRepository, UserRepository
from ...domain.value_objects import ScadaAccessPermission


@authentication_module.handler(UserHierarchyPermissionsUpdatedEvent)
async def user_hierarchy_permissions_updated(
    event: UserHierarchyPermissionsUpdatedEvent,
    user_repository: UserRepository,
    role_repository: RoleRepository,
):
    roles = await role_repository.get_by_user_id(event.user_id)

    allow_permissions = {
        permission for role in roles for permission in role.module_item_permission_names
    }
    allow_plant_ids = {plant.id for role in roles for plant in role.plants}
    allow_document_types = {document.type for role in roles for document in role.documents}
    allow_scada_permissions: defaultdict[GenericUUID, ScadaAccessPermission] = defaultdict(
        lambda: ScadaAccessPermission(
            id=GenericUUID.next_id(), local=ScadaPermission.DISABLE, remote=ScadaPermission.DISABLE
        )
    )

    descendants = await user_repository.get_descendants(
        event.user_id, include_self=True, skip_filter=True
    )
    for descendant in descendants:
        descendant.register_event(PermissionChangedEvent(user_id=descendant.id))
        created_roles = await role_repository.get_by_creator_id(descendant.id)
        for role in created_roles:
            role.module_item_permission_names = [
                permission
                for permission in role.module_item_permission_names
                if permission in allow_permissions
            ]
            role.plants = [plant for plant in role.plants if plant.id in allow_plant_ids]
            role.documents = [
                document for document in role.documents if document.type in allow_document_types
            ]
            role.scadas = [
                Scada(
                    id=scada.id,
                    name=scada.name,
                    local=min(
                        scada.local,
                        allow_scada_permissions[scada.id].local,
                    ),
                    remote=min(
                        scada.remote,
                        allow_scada_permissions[scada.id].remote,
                    ),
                )
                for scada in role.scadas
                if scada.id in allow_scada_permissions
            ]
    await role_repository.persist_all()
