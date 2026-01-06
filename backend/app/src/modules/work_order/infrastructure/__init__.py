from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.modules.work_order.application import work_order_module
from src.seedwork.infrastructure.database import get_session

from ..application.services import RawDataService
from ..application.assemblers import (
    MaintenanceRuleAssembler,
    WorkOrderAssembler,
    InstantCacheAssembler,
)
from ..domain.repositories import (
    MaintenanceRuleRepository,
    PlantRepository,
    UserRepository,
    WorkOrderRepository,
    InstantCacheRepository,
)
from ..domain.services import AccessPolicyService, MaintenanceRuleReviewService
from .repositories import (
    SqlAlchemyMaintenanceRuleRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyUserRepository,
    SqlAlchemyWorkOrderRepository,
    SqlAlchemyWorkOrderInstantCacheRepository,
)
from .services import TimeSeriesService


@work_order_module.injectable(UserRepository)
async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


@work_order_module.injectable(PlantRepository)
async def get_plant_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session)


@work_order_module.injectable(MaintenanceRuleRepository)
async def get_maintenance_rule_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyMaintenanceRuleRepository:
    return SqlAlchemyMaintenanceRuleRepository(session)


@work_order_module.injectable(WorkOrderRepository)
async def get_work_order_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyWorkOrderRepository:
    return SqlAlchemyWorkOrderRepository(session)


@work_order_module.injectable(InstantCacheRepository)
async def get_work_order_instant_cache_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyWorkOrderInstantCacheRepository:
    return SqlAlchemyWorkOrderInstantCacheRepository(session)


@work_order_module.injectable(InstantCacheAssembler)
async def get_instant_cache_assembler(
    maintenance_rule_repository: Annotated[
        MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
    ],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
) -> InstantCacheAssembler:
    return InstantCacheAssembler(
        maintenance_rule_repository=maintenance_rule_repository,
        plant_repository=plant_repository,
    )


@work_order_module.injectable(AccessPolicyService)
async def get_access_policy_service(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    maintenance_rule_repository: Annotated[
        MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
    ],
    work_order_repository: Annotated[WorkOrderRepository, Depends(get_work_order_repository)],
    instant_cache_repository: Annotated[
        InstantCacheRepository, Depends(get_work_order_instant_cache_repository)
    ],
) -> AccessPolicyService:
    return AccessPolicyService(
        plant_repository=plant_repository,
        maintenance_rule_repository=maintenance_rule_repository,
        work_order_repository=work_order_repository,
        instant_cache_repository=instant_cache_repository,
    )


@work_order_module.injectable(MaintenanceRuleReviewService)
async def get_maintenance_rule_review_service(
    maintenance_rule_repository: Annotated[
        MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
    ],
    work_order_repository: Annotated[WorkOrderRepository, Depends(get_work_order_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> MaintenanceRuleReviewService:
    return MaintenanceRuleReviewService(
        maintenance_rule_repository=maintenance_rule_repository,
        work_order_repository=work_order_repository,
        user_repository=user_repository,
    )


@work_order_module.injectable(WorkOrderAssembler)
async def get_work_order_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    maintenance_rule_repository: Annotated[
        MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
    ],
) -> WorkOrderAssembler:
    return WorkOrderAssembler(
        plant_repository=plant_repository,
        maintenance_rule_repository=maintenance_rule_repository,
    )


@work_order_module.injectable(MaintenanceRuleAssembler)
async def get_maintenance_rule_assembler(
    work_order_repository: Annotated[WorkOrderRepository, Depends(get_work_order_repository)],
    maintenance_rule_repository: Annotated[
        MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
    ],
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    work_order_assembler: Annotated[WorkOrderAssembler, Depends(get_work_order_assembler)],
) -> MaintenanceRuleAssembler:
    return MaintenanceRuleAssembler(
        maintenance_rule_repository=maintenance_rule_repository,
        work_order_repository=work_order_repository,
        plant_repository=plant_repository,
        work_order_assembler=work_order_assembler,
    )


@work_order_module.injectable(RawDataService)
async def get_raw_data_service(
    session: Annotated[Session, Depends(get_session)],
) -> TimeSeriesService:
    return TimeSeriesService(session=session)
