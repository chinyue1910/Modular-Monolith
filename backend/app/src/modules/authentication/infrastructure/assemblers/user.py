from ...application.assemblers import UserAssembler
from ...domain.repositories import RoleRepository, PlantRepository
from ..repositories import SqlAlchemyRoleRepository, SqlAlchemyPlantRepository
from typing import Annotated
from fastapi import Depends


class UserAssemblerFactory(UserAssembler):
    def __init__(
        self,
        role_repository: Annotated[RoleRepository, Depends(SqlAlchemyRoleRepository)],
        plant_repository: Annotated[PlantRepository, Depends(SqlAlchemyPlantRepository)],
    ):
        super().__init__(role_repository=role_repository, plant_repository=plant_repository)
