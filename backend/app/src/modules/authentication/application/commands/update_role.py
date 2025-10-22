from dataclasses import dataclass, field


from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import Plant, Scada
from ...domain.repositories import RoleRepository, PlantRepository, UserRepository
from ...domain.services import AccessPolicyService
from src.modules.shared.application.providers import OAuth2Provider, UnitOfWorkProvider
from ...domain.events import RoleUpdatedEvent


@dataclass
class UpdateRoleCommand(Command):
    role_id: GenericUUID
    name: str
    active: bool = True
    permissions: list[str] = field(default_factory=list)
    plant_ids: list[GenericUUID] = field(default_factory=list)
    scada_ids: list[GenericUUID] = field(default_factory=list)


async def update_role(
    command: UpdateRoleCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    uow_provider: UnitOfWorkProvider,
    oauth2_provider: OAuth2Provider,
):
    current_user = await oauth2_provider.get_current_user()
    role = await access_policy_service.can_access_role(
        role_id=command.role_id, current_user_id=current_user.id
    )
    created_roles = await role_repository.get_by_creator_id(current_user.id)

    if any(role.name == command.name for role in created_roles if role.id != command.role_id):
        raise ApplicationException(message="角色名稱已存在。", status_code=400)

    roles = await role_repository.get_by_user_id(current_user.id)
    permissions = {permission for role in roles for permission in role.module_item_permission_names}
    plant_ids = {plant.id for role in roles for plant in role.plants}
    scada_ids = {scada.id for role in roles for scada in role.scadas}

    if not set(command.permissions).issubset(permissions):
        raise ApplicationException(message="包含未註冊的權限。", status_code=400)

    if not set(command.plant_ids).issubset(plant_ids):
        raise ApplicationException(message="包含無權限的廠區。", status_code=400)

    plants = await plant_repository.get_by_ids(command.plant_ids)
    allow_scada_ids = {scada.id for plant in plants for scada in plant.scadas}

    if not set(command.scada_ids).issubset(scada_ids & allow_scada_ids):
        raise ApplicationException(message="包含無權限的SCADA。", status_code=400)

    role.name = command.name
    role.active = command.active
    role.module_item_permission_names = command.permissions
    role.plants = [Plant(id=plant_id) for plant_id in command.plant_ids]
    role.scadas = [Scada(id=scada_id) for scada_id in command.scada_ids]

    users = await user_repository.get_by_role_id(role.id)
    for user in users:
        user.register_event(RoleUpdatedEvent(user_id=user.id))

    await role_repository.persist(role)
    await uow_provider.commit()
