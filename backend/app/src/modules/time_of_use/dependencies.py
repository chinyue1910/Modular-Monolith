from typing import Annotated

from fastapi import Depends

from .domain.repositories import TimeOfUseRepository, PlantRepository, AreaRepository
from .domain.services import AccessPolicyService
from .infrastructure.repositories import (
    SqlAlchemyTimeOfUseRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyAreaRepository,
)
from src.seedwork.infrastructure.database import SessionDep


async def get_time_of_use_repository(session: SessionDep) -> SqlAlchemyTimeOfUseRepository:
    return SqlAlchemyTimeOfUseRepository(session)


async def get_plant_repository(session: SessionDep) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session)


async def get_area_repository(session: SessionDep) -> SqlAlchemyAreaRepository:
    return SqlAlchemyAreaRepository(session)


async def get_access_policy_service(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(plant_repository=plant_repository)


class TimeOfUseModule:
    def __init__(
        self,
        time_of_use_repository: Annotated[TimeOfUseRepository, Depends(get_time_of_use_repository)],
        plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
        area_repository: Annotated[AreaRepository, Depends(get_area_repository)],
        access_policy_service: Annotated[AccessPolicyService, Depends(get_access_policy_service)],
    ):
        self._dependencies = {
            AccessPolicyService: access_policy_service,
            TimeOfUseRepository: time_of_use_repository,
            PlantRepository: plant_repository,
            AreaRepository: area_repository,
        }

    @property
    def dependencies(self):
        return self._dependencies


TimeOfUseModuleDep = Annotated[TimeOfUseModule, Depends(TimeOfUseModule)]