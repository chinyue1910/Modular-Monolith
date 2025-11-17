from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Plant
from ...domain.repositories import PlantRepository


@dataclass(kw_only=True)
class CreatePlantCommand(Command):
    plant_uid: str = field(metadata={"description": "The unique identifier for the plant"})
    name: str = field(metadata={"description": "The name of the plant"})
    country: str | None = field(default=None, metadata={"description": "The country of the plant"})
    state: str | None = field(default=None, metadata={"description": "The state of the plant"})
    city: str | None = field(default=None, metadata={"description": "The city of the plant"})
    address: str | None = field(default=None, metadata={"description": "The address of the plant"})
    longitude: float | None = field(
        default=None, metadata={"description": "The longitude of the plant"}
    )
    latitude: float | None = field(
        default=None, metadata={"description": "The latitude of the plant"}
    )
    remark: str | None = field(
        default=None, metadata={"description": "Optional remark for the plant"}
    )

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
