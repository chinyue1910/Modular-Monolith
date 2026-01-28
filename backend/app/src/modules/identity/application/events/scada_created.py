from src.modules.identity.application import identity_module
from src.modules.iot_infra.domain.events import ScadaCreatedEvent

from ...domain.repositories import RoleRepository, UserRepository


@identity_module.register_handler(ScadaCreatedEvent)
async def scada_created(
    event: ScadaCreatedEvent,
    user_repository: UserRepository,
    role_repository: RoleRepository,
) -> None:
    if (user := await user_repository.get_creator_by_scada_id(event.aggregate_id)) is None:
        return

    users = await user_repository.get_ancestors(user.id, include_self=True)

    SCADA_SETTING_CREATE_PERMISSION = "scada_setting:create_scada"

    for user in users:
        roles = await role_repository.get_by_user_id(user.id)
        roles_having_permission = [
            role for role in roles if role.has_permission(SCADA_SETTING_CREATE_PERMISSION)
        ]
        for role in roles_having_permission:
            role.attach_scada(event.aggregate_id)

    await role_repository.persist_all()
