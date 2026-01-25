from collections.abc import Awaitable
from dataclasses import dataclass, field
from typing import Callable

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.entities import Plant
from ...domain.events import PlantDeletedEvent
from ...domain.repositories import PlantRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeletePlantCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "The ID of the plant to be deleted"})


@iot_infra_module.register_handler(DeletePlantCommand)
async def delete_plant(
    command: DeletePlantCommand,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    publish_event: Callable[[DomainEvent], Awaitable[None]],
    current_user: CurrentUser,
) -> None:
    plant = await access_policy_service.can_access_plant(
        plant_id=command.plant_id, current_user_id=current_user.id
    )

    if len(plant.gateway_ids) > 0 or len(plant.sensor_tag_ids) > 0:
        raise ApplicationException("無法刪除案場，因為它仍然有關聯的 Gateway 或 SensorTag", 400)

    await publish_event(
        PlantDeletedEvent(
            aggregate_id=plant.id,
            aggregate_type=Plant.__name__,
            event_type=PlantDeletedEvent.__name__,
        )
    )
    await plant_repository.remove(plant)
