from dataclasses import dataclass

from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.domain.events import PermissionChangedEvent

from ...domain.repositories import PlantRepository, UserRepository
from ...domain.value_objects import UserId


@dataclass
class DeletePlantCommand(Command):
    plant_id: str
    current_user_id: UserId


@iot_infra_module.handler(DeletePlantCommand)
async def delete_plant(
    command: DeletePlantCommand,
    plant_repository: PlantRepository,
    user_repository: UserRepository,
) -> None:
    plants = await plant_repository.get_by_user_id(command.current_user_id)
    plant = next((plant for plant in plants if plant.id == command.plant_id), None)
    if plant is None:
        raise ApplicationException(message="案場不存在或無權限存取", status_code=403)

    if len(plant.node_ids) or len(plant.gateway_ids):
        raise ApplicationException(message="無法刪除有設備或閘道器的案場", status_code=403)

    users = await user_repository.get_by_role_plant_id(plant.id)
    for user in users:
        user.register_event(PermissionChangedEvent(user_id=user.id))

    await plant_repository.remove(plant)
