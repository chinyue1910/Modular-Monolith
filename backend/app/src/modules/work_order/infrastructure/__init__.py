from typing import Annotated

from fastapi import Depends

from src.modules.shared.application.providers import CacheProvider, EmbedProvider
from src.modules.shared.infrastructure import get_cache_provider, get_embed_provider
from src.modules.work_order.application import work_order_module
from src.seedwork.infrastructure.database import get_generic_session, DataBaseSession

from ..application.services import RawDataService
from ..application.assemblers import MaintenanceRuleAssembler, WorkOrderAssembler
from ..domain.repositories import (
    MaintenanceRuleRepository,
    PlantRepository,
    UserRepository,
    WorkOrderRepository,
)
from ..domain.services import AccessPolicyService, MaintenanceRuleReviewService
from .repositories import (
    SqlAlchemyMaintenanceRuleRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyUserRepository,
    SqlAlchemyWorkOrderRepository,
)
from .services import TimeSeriesService


@work_order_module.register_dependency(UserRepository)
async def get_user_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session.connection)


@work_order_module.register_dependency(PlantRepository)
async def get_plant_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session.connection)


@work_order_module.register_dependency(MaintenanceRuleRepository)
async def get_maintenance_rule_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
    embed_provider: Annotated[EmbedProvider, Depends(get_embed_provider)],
) -> SqlAlchemyMaintenanceRuleRepository:
    return SqlAlchemyMaintenanceRuleRepository(session.connection, embed_provider)


@work_order_module.register_dependency(WorkOrderRepository)
async def get_work_order_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
    embed_provider: Annotated[EmbedProvider, Depends(get_embed_provider)],
) -> SqlAlchemyWorkOrderRepository:
    return SqlAlchemyWorkOrderRepository(session.connection, embed_provider)


@work_order_module.register_dependency(AccessPolicyService)
async def get_access_policy_service(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    maintenance_rule_repository: Annotated[
        MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
    ],
    work_order_repository: Annotated[WorkOrderRepository, Depends(get_work_order_repository)],
    cache_provider: Annotated[CacheProvider, Depends(get_cache_provider)],
) -> AccessPolicyService:
    return AccessPolicyService(
        plant_repository=plant_repository,
        maintenance_rule_repository=maintenance_rule_repository,
        work_order_repository=work_order_repository,
        cache_provider=cache_provider,
    )


@work_order_module.register_dependency(MaintenanceRuleReviewService)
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


@work_order_module.register_dependency(WorkOrderAssembler)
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


@work_order_module.register_dependency(MaintenanceRuleAssembler)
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


@work_order_module.register_dependency(RawDataService)
async def get_raw_data_service(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> TimeSeriesService:
    return TimeSeriesService(session=session.connection)
