from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum

from ...domain.entities import Node
from ...domain.repositories import NodeRepository, PlantRepository, SensorTagRepository
from ..dtos import DeviceDto
from .sensor_tag import SensorTagAssembler


class DeviceAssembler:
    def __init__(
        self,
        node_repository: NodeRepository,
        plant_repository: PlantRepository,
        sensor_tag_repository: SensorTagRepository,
        sensor_tag_assembler: SensorTagAssembler,
    ):
        self._node_repository: NodeRepository = node_repository
        self._plant_repository: PlantRepository = plant_repository
        self._sensor_tag_repository: SensorTagRepository = sensor_tag_repository
        self._sensor_tag_assembler: SensorTagAssembler = sensor_tag_assembler

    async def to_dto(self, node: Node) -> DeviceDto:
        if node.device_type is None:
            raise ApplicationException(detail="The provided node is not a device.", status_code=400)

        plant = await self._plant_repository.get_by_id(node.plant_id)
        sensor_tags = await self._sensor_tag_repository.get_by_ids(node.sensor_tag_ids)

        return DeviceDto(
            **node.to_dict(
                exclude={"parent_id", "sensor_tag_ids", "node_ids", "creator", "timestamp"}
            ),
            plant_name=plant.name if plant else None,
            sensor_tags=[
                await self._sensor_tag_assembler.to_dto(sensor_tag) for sensor_tag in sensor_tags
            ],
            creator=node.creator.name if node.creator else None,
        )
