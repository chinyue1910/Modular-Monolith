from typing import Annotated

from fastapi import Depends

from ...application.assemblers import RoleAssembler
from ...domain.repositories import UserRepository, PlantRepository
from ..repositories import SqlAlchemyUserRepository, SqlAlchemyPlantRepository


class RoleAssemblerFactory(RoleAssembler):
    def __init__(
        self,
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
    ):
        super().__init__(user_repository=user_repository, plant_repository=plant_repository)
