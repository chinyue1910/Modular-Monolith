from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import PlantRepository
from ...domain.services import AccessPolicyService


@dataclass
class UpdatePlantCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "The ID of the plant to be updated"})
    name: str = field(metadata={"description": "The new name of the plant"})
    country: str | None = field(
        default=None, metadata={"description": "The new country of the plant"}
    )
    state: str | None = field(default=None, metadata={"description": "The new state of the plant"})
    city: str | None = field(default=None, metadata={"description": "The new city of the plant"})
    address: str | None = field(
        default=None, metadata={"description": "The new address of the plant"}
    )
    longitude: float | None = field(
        default=None, metadata={"description": "The new longitude of the plant"}
    )
    latitude: float | None = field(
        default=None, metadata={"description": "The new latitude of the plant"}
    )
    remark: str | None = field(
        default=None, metadata={"description": "The new remark of the plant"}
    )

    def __post_init__(self):
        if self.longitude and not (-180.0 <= self.longitude <= 180.0):
            raise ApplicationException("Longitude must be between -180 and 180 degrees.", 400)
        if self.latitude and not (-90.0 <= self.latitude <= 90.0):
            raise ApplicationException("Latitude must be between -90 and 90 degrees.", 400)


@iot_infra_module.add(UpdatePlantCommand)
async def update_plant(
    command: UpdatePlantCommand,
    plant_repository: PlantRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(command.plant_id, current_user.id)

    plant.rename(command.name)
    plant.update_address(
        country=command.country, state=command.state, city=command.city, address=command.address
    )
    plant.update_location(longitude=command.longitude, latitude=command.latitude)
    plant.update_remark(remark=command.remark)
    await plant_repository.persist(plant)
