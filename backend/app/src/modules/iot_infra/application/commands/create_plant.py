from dataclasses import dataclass

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Plant
from ...domain.repositories import PlantRepository


@dataclass(kw_only=True)
class CreatePlantCommand(Command):
    plant_uid: str
    name: str
    country: str | None = None
    state: str | None = None
    city: str | None = None
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    remark: str | None = None

    def __post_init__(self):
        if self.longitude and not (-180.0 <= self.longitude <= 180.0):
            raise ApplicationException("Longitude must be between -180 and 180 degrees.", 400)
        if self.latitude and not (-90.0 <= self.latitude <= 90.0):
            raise ApplicationException("Latitude must be between -90 and 90 degrees.", 400)


@iot_infra_module.add(CreatePlantCommand)
async def create_plant(
    command: CreatePlantCommand,
    plant_repository: PlantRepository,
    oauth2_provider: OAuth2Provider,
) -> None:
    plant = await plant_repository.get_by_plant_uid(command.plant_uid)
    if plant is not None:
        raise ApplicationException("案場 UID 已存在", 400)

    current_user = await oauth2_provider.get_current_user()
    plant = Plant.create(
        plant_uid=command.plant_uid,
        name=command.name,
        country=command.country,
        state=command.state,
        city=command.city,
        address=command.address,
        longitude=command.longitude,
        latitude=command.latitude,
        created_by_id=current_user.id,
    )
    await plant_repository.add(plant)
