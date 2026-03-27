from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import PlantRepository
from ...domain.services import AccessPolicyService


@dataclass
class UpdatePlantCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})
    name: str = field(metadata={"description": "案場名稱"})
    country: str | None = field(default=None, metadata={"description": "國家"})
    state: str | None = field(default=None, metadata={"description": "州"})
    city: str | None = field(default=None, metadata={"description": "城市"})
    address: str | None = field(default=None, metadata={"description": "地址"})
    longitude: float | None = field(default=None, metadata={"description": "經度"})
    latitude: float | None = field(default=None, metadata={"description": "緯度"})

    def __post_init__(self):
        if self.longitude and not (-180.0 <= self.longitude <= 180.0):
            raise ApplicationException("經度必須介於 -180 和 180 度之間。", 400)
        if self.latitude and not (-90.0 <= self.latitude <= 90.0):
            raise ApplicationException("緯度必須介於 -90 和 90 度之間。", 400)


@iot_infra_module.register_handler(UpdatePlantCommand)
async def update_plant(
    command: UpdatePlantCommand,
    plant_repository: PlantRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    plant = await access_policy_service.can_access_plant(command.plant_id, current_user.id)

    plant.rename(command.name)
    plant.update_address(
        country=command.country, state=command.state, city=command.city, address=command.address
    )
    plant.update_location(longitude=command.longitude, latitude=command.latitude)
    await plant_repository.persist(plant)
