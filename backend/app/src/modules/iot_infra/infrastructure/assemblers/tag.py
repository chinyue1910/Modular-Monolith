from typing import Annotated

from fastapi import Depends

from ...application.assemblers import TagAssembler
from ...domain.repositories import PlantRepository, GatewayRepository
from ..repositories import SqlAlchemyPlantRepository, SqlAlchemyGatewayRepository


class TagAssemblerFactory(TagAssembler):
    def __init__(
        self,
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
        gateway_repository: Annotated[GatewayRepository, Depends(SqlAlchemyGatewayRepository)],
    ):
        super().__init__(plant_repository=plant_repository, gateway_repository=gateway_repository)
