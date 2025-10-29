from dataclasses import asdict

from ...domain.entities import Node
from ...domain.repositories import NodeRepository, TagRepository, UserRepository, PlantRepository
from ..dtos import NodeDto
from .tag import TagAssembler


class NodeAssembler:
    def __init__(
        self,
        node_repository: NodeRepository,
        tag_repository: TagRepository,
        user_repository: UserRepository,
        plant_repository: PlantRepository,
        tag_assembler: TagAssembler,
    ):
        self._node_repository = node_repository
        self._tag_repository = tag_repository
        self._user_repository = user_repository
        self._plant_repository = plant_repository
        self._tag_assembler = tag_assembler

    async def to_dto(self, node: Node) -> NodeDto:
        plant = await self._plant_repository.get_by_id(node.plant_id)
        tags = await self._tag_repository.get_by_ids(node.tag_ids)
        nodes = await self._node_repository.get_by_ids(node.node_ids)
        user = (
            await self._user_repository.get_by_id(node.created_by_id)
            if node.created_by_id
            else None
        )

        return NodeDto(
            **asdict(node),
            plant_id=plant.id,  # type: ignore
            plant_name=plant.name,  # type: ignore
            tags=[await self._tag_assembler.to_dto(tag) for tag in tags],
            nodes=[await self.to_dto(node) for node in nodes],
            creator=user.name if user else None,
        )
