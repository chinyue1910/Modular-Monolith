from dataclasses import dataclass

from src.modules.authentication.domain.events import PermissionChangedEvent
from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import PlantRepository, UserRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeletePlantCommand(Command):
    plant_id: GenericUUID


@iot_infra_module.handler(DeletePlantCommand)
async def delete_plant(
    command: DeletePlantCommand,
    plant_repository: PlantRepository,
    user_repository: UserRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(
        plant_id=command.plant_id,
        current_user_id=current_user.id,
    )

    users = await user_repository.get_by_plant_id(plant.id)
    for user in users:
        user.register_event(PermissionChangedEvent(user_id=user.id))

    await plant_repository.remove(plant)
