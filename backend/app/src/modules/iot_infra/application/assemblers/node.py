from dataclasses import asdict

from ...domain.entities import Node
from ...domain.repositories import NodeRepository, SensorTagRepository, PlantRepository
from ..dtos import NodeDto
from .sensor_tag import SensorTagAssembler


class NodeAssembler:
    def __init__(
        self,
        node_repository: NodeRepository,
        sensor_tag_repository: SensorTagRepository,
        plant_repository: PlantRepository,
        sensor_tag_assembler: SensorTagAssembler,
    ):
        self._node_repository = node_repository
        self._sensor_tag_repository = sensor_tag_repository
        self._plant_repository = plant_repository
        self._sensor_tag_assembler = sensor_tag_assembler

    async def to_dto(self, node: Node) -> NodeDto:
        plant = await self._plant_repository.get_by_id(node.plant_id)
        sensor_tags = await self._sensor_tag_repository.get_by_ids(node.sensor_tag_ids)
        nodes = await self._node_repository.get_by_ids(node.node_ids)

        return NodeDto(
            **node.to_dict(
                exclude={"parent_id", "sensor_tag_ids", "node_ids", "creator", "timestamp"}
            ),
            plant_name=plant.name,  # type: ignore
            sensor_tags=[
                await self._sensor_tag_assembler.to_dto(sensor_tag) for sensor_tag in sensor_tags
            ],
            nodes=[await self.to_dto(node) for node in nodes],
            creator=node.creator.name if node.creator else None,
        )
