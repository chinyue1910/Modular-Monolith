from typing import Annotated

from fastapi import Depends

from ...application.assemblers import NodeAssembler, TagAssembler
from ...domain.repositories import NodeRepository, TagRepository, UserRepository, PlantRepository
from ..repositories import (
    SqlAlchemyPlantRepository,
    SqlAlchemyTagRepository,
    SqlAlchemyUserRepository,
    SqlAlchemyNodeRepository,
)
from .tag import TagAssemblerFactory


class NodeAssemblerFactory(NodeAssembler):
    def __init__(
        self,
        node_repository: Annotated[NodeRepository, Depends(SqlAlchemyNodeRepository)],
        tag_repository: Annotated[TagRepository, Depends(SqlAlchemyTagRepository)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
        tag_assembler: Annotated[TagAssembler, Depends(TagAssemblerFactory)],
    ):
        super().__init__(
            node_repository=node_repository,
            tag_repository=tag_repository,
            user_repository=user_repository,
            plant_repository=plant_repository,
            tag_assembler=tag_assembler,
        )
