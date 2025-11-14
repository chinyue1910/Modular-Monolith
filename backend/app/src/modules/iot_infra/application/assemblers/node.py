from dataclasses import asdict

from ...domain.entities import Node
from ...domain.repositories import NodeRepository, TagRepository, PlantRepository
from ..dtos import NodeDto
from .tag import TagAssembler


class NodeAssembler:
    def __init__(
        self,
        node_repository: NodeRepository,
        tag_repository: TagRepository,
        plant_repository: PlantRepository,
        tag_assembler: TagAssembler,
    ):
        self._node_repository = node_repository
        self._tag_repository = tag_repository
        self._plant_repository = plant_repository
        self._tag_assembler = tag_assembler

    async def to_dto(self, node: Node) -> NodeDto:
        plant = await self._plant_repository.get_by_id(node.plant_id)
        tags = await self._tag_repository.get_by_ids(node.tag_ids)
        nodes = await self._node_repository.get_by_ids(node.node_ids)

        return NodeDto(
            **node.to_dict(exclude={"parent_id", "tag_ids", "node_ids", "creator", "timestamp"}),
            plant_name=plant.name,  # type: ignore
            tags=[await self._tag_assembler.to_dto(tag) for tag in tags],
            nodes=[await self.to_dto(node) for node in nodes],
            creator=node.creator.name if node.creator else None,
        )
