from typing import Annotated

from fastapi import Depends

from ...application.assemblers import NodeAssembler, TagAssembler
from ...domain.repositories import NodeRepository, TagRepository, PlantRepository
from ..repositories import (
    SqlAlchemyPlantRepository,
    SqlAlchemyTagRepository,
    SqlAlchemyNodeRepository,
)
from .tag import TagAssemblerFactory


class NodeAssemblerFactory(NodeAssembler):
    def __init__(
        self,
        node_repository: Annotated[NodeRepository, Depends(SqlAlchemyNodeRepository)],
        tag_repository: Annotated[TagRepository, Depends(SqlAlchemyTagRepository)],
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
        tag_assembler: Annotated[TagAssembler, Depends(TagAssemblerFactory)],
    ):
        super().__init__(
            node_repository=node_repository,
            tag_repository=tag_repository,
            plant_repository=plant_repository,
            tag_assembler=tag_assembler,
        )
