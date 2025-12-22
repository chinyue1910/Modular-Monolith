from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.seedwork.dependencies import CoreContainer
from src.seedwork.infrastructure.database import get_session

from .application.services import ConsumptionDataProcessor
from .domain.repositories import AreaRepository, PlantRepository, TimeOfUseRepository
from .domain.services import AccessPolicyService
from .infrastructure.repositories import (
    SqlAlchemyAreaRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyTimeOfUseRepository,
)
from .infrastructure.services import PandasDataProcessor


async def get_time_of_use_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyTimeOfUseRepository:
    return SqlAlchemyTimeOfUseRepository(session)


async def get_plant_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session)


async def get_area_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyAreaRepository:
    return SqlAlchemyAreaRepository(session)


async def get_access_policy_service(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(plant_repository=plant_repository)


class Container(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                AccessPolicyService: Annotated[
                    AccessPolicyService, Depends(get_access_policy_service)
                ],
                TimeOfUseRepository: Annotated[
                    TimeOfUseRepository, Depends(get_time_of_use_repository)
                ],
                PlantRepository: Annotated[PlantRepository, Depends(get_plant_repository)],
                AreaRepository: Annotated[AreaRepository, Depends(get_area_repository)],
                ConsumptionDataProcessor: Annotated[ConsumptionDataProcessor, PandasDataProcessor],
            }
        )
