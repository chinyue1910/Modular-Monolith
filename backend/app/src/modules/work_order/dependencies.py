from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.seedwork.dependencies import CoreContainer
from src.seedwork.infrastructure.database import get_session

from .application.assemblers import MaintenanceRuleAssembler, WorkOrderAssembler
from .application.services import InstantCacheService
from .domain.repositories import (
    MaintenanceRuleRepository,
    PlantRepository,
    WorkOrderRepository,
    UserRepository,
)
from .domain.services import AccessPolicyService, MaintenanceRuleReviewService
from .infrastructure.repositories import (
    SqlAlchemyMaintenanceRuleRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyWorkOrderRepository,
    SqlAlchemyUserRepository,
)
from .infrastructure.services import InstantCache


async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


async def get_plant_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session)


async def get_maintenance_rule_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyMaintenanceRuleRepository:
    return SqlAlchemyMaintenanceRuleRepository(session)


async def get_work_order_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyWorkOrderRepository:
    return SqlAlchemyWorkOrderRepository(session)


async def get_instant_cache_service(
    session: Annotated[Session, Depends(get_session)],
    work_order_repository: Annotated[WorkOrderRepository, Depends(get_work_order_repository)],
) -> InstantCache:
    return InstantCache(session=session, work_order_repository=work_order_repository)


async def get_access_policy_service(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    maintenance_rule_repository: Annotated[
        MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
    ],
    work_order_repository: Annotated[WorkOrderRepository, Depends(get_work_order_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        plant_repository=plant_repository,
        maintenance_rule_repository=maintenance_rule_repository,
        work_order_repository=work_order_repository,
    )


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


class Container(CoreContainer):
    def __init__(self) -> None:
        super().__init__(
            {
                AccessPolicyService: Annotated[
                    AccessPolicyService, Depends(get_access_policy_service)
                ],
                MaintenanceRuleReviewService: Annotated[
                    MaintenanceRuleReviewService, Depends(get_maintenance_rule_review_service)
                ],
                InstantCacheService: Annotated[
                    InstantCacheService, Depends(get_instant_cache_service)
                ],
                WorkOrderAssembler: Annotated[
                    WorkOrderAssembler, Depends(get_work_order_assembler)
                ],
                MaintenanceRuleAssembler: Annotated[
                    MaintenanceRuleAssembler, Depends(get_maintenance_rule_assembler)
                ],
                MaintenanceRuleRepository: Annotated[
                    MaintenanceRuleRepository, Depends(get_maintenance_rule_repository)
                ],
                PlantRepository: Annotated[PlantRepository, Depends(get_plant_repository)],
                WorkOrderRepository: Annotated[
                    WorkOrderRepository, Depends(get_work_order_repository)
                ],
                UserRepository: Annotated[UserRepository, Depends(get_user_repository)],
            }
        )
