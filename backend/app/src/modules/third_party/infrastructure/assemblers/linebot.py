from typing import Annotated

from fastapi import Depends

from ...application.assemblers import LineBotAssembler
from ...domain.repositories import PlantRepository
from ..repositories import SqlAlchemyPlantRepository


class LineBotAssemblerFactory(LineBotAssembler):
    def __init__(
        self, plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)]
    ):
        super().__init__(plant_repository=plant_repository)
