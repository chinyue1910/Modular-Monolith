from dataclasses import dataclass

from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.modules.iot_infra.application import iot_infra_module

from ...domain.repositories import PlantRepository
from ...domain.value_objects import UserId, PlantId, Address, Geolocation


@dataclass
class UpdatePlantCommand(Command):
    plant_id: PlantId
    name: str
    country: str | None = None
    state: str | None = None
    city: str | None = None
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    remark: str | None = None
    current_user_id: UserId


@iot_infra_module.handler(UpdatePlantCommand)
async def update_plant(command: UpdatePlantCommand, plant_repository: PlantRepository) -> None:
    plants = await plant_repository.get_by_user_id(command.current_user_id)
    plant = next((plant for plant in plants if plant.id == command.plant_id), None)
    if plant is None:
        raise ApplicationException(message="案場不存在或無權限存取", status_code=403)

    plant.name = command.name
    plant.address = Address(
        country=command.country,
        state=command.state,
        city=command.city,
        address=command.address,
    )
    plant.location = Geolocation(
        longitude=command.longitude,
        latitude=command.latitude,
    )
    plant.remark = command.remark
    await plant_repository.persist(plant)
