from typing import Annotated

from fastapi import Depends

from src.modules.ems.application import ems_module
from src.seedwork.infrastructure.database import get_generic_session, DataBaseSession

from ..application.services import ConsumptionDataProcessor
from ..domain.repositories import AreaRepository, PlantRepository, TimeOfUseRepository
from ..domain.services import AccessPolicyService
from .repositories import (
    SqlAlchemyAreaRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyTimeOfUseRepository,
)
from .services import PandasDataProcessor


@ems_module.register_dependency(TimeOfUseRepository)
async def get_time_of_use_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyTimeOfUseRepository:
    return SqlAlchemyTimeOfUseRepository(session.connection)


@ems_module.register_dependency(PlantRepository)
async def get_plant_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session.connection)


@ems_module.register_dependency(AreaRepository)
async def get_area_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyAreaRepository:
    return SqlAlchemyAreaRepository(session.connection)


@ems_module.register_dependency(AccessPolicyService)
async def get_access_policy_service(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(plant_repository=plant_repository)


@ems_module.register_dependency(ConsumptionDataProcessor)
async def get_consumption_data_processor(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> PandasDataProcessor:
    return PandasDataProcessor(session=session.connection)
