from ...domain.entities import Node
from ...domain.repositories import NodeRepository, PlantRepository
from ..dtos import NodeDto


class NodeAssembler:
    def __init__(self, node_repository: NodeRepository, plant_repository: PlantRepository):
        self._node_repository: NodeRepository = node_repository
        self._plant_repository: PlantRepository = plant_repository

    async def to_dto(self, node: Node) -> NodeDto:
        plant = await self._plant_repository.get_by_id(node.plant_id)
        nodes = await self._node_repository.get_by_ids(node.node_ids)

        return NodeDto(
            **node.to_dict(
                exclude={
                    "device_type",
                    "parent_id",
                    "sensor_tag_ids",
                    "node_ids",
                    "creator",
                    "timestamp",
                }
            ),
            plant_name=plant.name if plant else None,
            nodes=[await self.to_dto(node) for node in nodes],
            creator=node.creator.name if node.creator else None,
        )
