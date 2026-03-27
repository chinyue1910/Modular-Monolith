from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Plant
from ...domain.repositories import PlantRepository


@dataclass(kw_only=True)
class CreatePlantCommand(Command):
    plant_uid: str = field(metadata={"description": "案場 UID"})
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


@iot_infra_module.register_handler(CreatePlantCommand)
async def create_plant(command: CreatePlantCommand, plant_repository: PlantRepository) -> None:
    plant = await plant_repository.get_by_plant_uid(command.plant_uid)
    if plant is not None:
        raise ApplicationException("案場 UID 已存在", 400)

    plant = Plant.create(plant_uid=command.plant_uid, name=command.name)
    plant.update_address(
        country=command.country,
        state=command.state,
        city=command.city,
        address=command.address,
    )
    plant.update_location(longitude=command.longitude, latitude=command.latitude)
    await plant_repository.add(plant)
