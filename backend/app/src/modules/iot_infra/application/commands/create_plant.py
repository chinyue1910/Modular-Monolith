from dataclasses import dataclass

from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.application.providers import OAuth2Provider

from ...domain.repositories import PlantRepository, UserRepository
from ...domain.entities import Plant


@dataclass(kw_only=True)
class CreatePlantCommand(Command):
    plant_uid: str
    tenant_id: GenericUUID | None = None
    name: str
    country: str | None = None
    state: str | None = None
    city: str | None = None
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    remark: str | None = None


@iot_infra_module.handler(CreatePlantCommand)
async def create_plant(
    command: CreatePlantCommand,
    plant_repository: PlantRepository,
    user_repository: UserRepository,
    oauth2_provider: OAuth2Provider,
) -> None:
    plant = await plant_repository.get_by_plant_uid(command.plant_uid)
    if plant is not None:
        raise ApplicationException(message="案場 UID 已存在", status_code=400)

    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    command.tenant_id = current_user.tenant_id if current_user else command.tenant_id
    if command.tenant_id is None:
        raise ApplicationException(message="未指定案場所屬租戶", status_code=400)

    plant = Plant.create(
        plant_uid=command.plant_uid,
        tenant_id=command.tenant_id,
        name=command.name,
        country=command.country,
        state=command.state,
        city=command.city,
        address=command.address,
        longitude=command.longitude,
        latitude=command.latitude,
    )

    tenant_users = await user_repository.get_by_tenant_id(plant.tenant_id, skip_filter=True)

    SYSTEM_SETTING_UPDATE_PERMISSION = PermissionName("system_setting:update_system_setting")

    tmp_user = next((user for user in tenant_users if user.id == plant.created_by_id), None)
    while tmp_user:
        if tmp_user.has_permission(SYSTEM_SETTING_UPDATE_PERMISSION):
            plant.role_ids.extend(
                [
                    role.id
                    for role in tmp_user.roles
                    if role.has_permission(SYSTEM_SETTING_UPDATE_PERMISSION)
                ]
            )
            tmp_user.register_event(PermissionChangedEvent(user_id=tmp_user.id))

        tmp_user = next((user for user in tenant_users if user.id == tmp_user.created_by_id), None)

    await plant_repository.add(plant)
