from typing import Annotated

from fastapi import Depends

from src.modules.alarm.application import alarm_module
from src.seedwork.infrastructure.database import DataBaseSession, get_generic_session

from ..domain.repositories import AlertRuleRepository, PlantRepository, AlertRecordRepository
from ..domain.services import AccessPolicyService
from .repositories import (
    SqlAlchemyAlertRuleRepository,
    SqlAlchemyPlantRepository,
    SqlAlchemyAlertRecordRepository,
)
from ..application.assemblers import AlertRuleAssembler, AlertRecordAssembler
from ..application.services import RawDataService
from .services import TimeSeriesService


@alarm_module.register_dependency(AlertRuleRepository)
async def get_alert_rule_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyAlertRuleRepository:
    return SqlAlchemyAlertRuleRepository(session.connection)


@alarm_module.register_dependency(PlantRepository)
async def get_plant_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyPlantRepository:
    return SqlAlchemyPlantRepository(session.connection)


@alarm_module.register_dependency(AlertRecordRepository)
async def get_alert_record_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyAlertRecordRepository:
    return SqlAlchemyAlertRecordRepository(session.connection)


@alarm_module.register_dependency(AccessPolicyService)
async def get_access_policy_service(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    alert_rule_repository: Annotated[AlertRuleRepository, Depends(get_alert_rule_repository)],
    alert_record_repository: Annotated[AlertRecordRepository, Depends(get_alert_record_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(
        plant_repository=plant_repository,
        alert_rule_repository=alert_rule_repository,
        alert_record_repository=alert_record_repository,
    )


@alarm_module.register_dependency(AlertRuleAssembler)
async def get_alert_rule_assembler(
    alert_rule_repository: Annotated[AlertRuleRepository, Depends(get_alert_rule_repository)],
) -> AlertRuleAssembler:
    return AlertRuleAssembler(alert_rule_repository=alert_rule_repository)


@alarm_module.register_dependency(AlertRecordAssembler)
async def get_alert_record_assembler(
    plant_repository: Annotated[PlantRepository, Depends(get_plant_repository)],
    alert_rule_repository: Annotated[AlertRuleRepository, Depends(get_alert_rule_repository)],
) -> AlertRecordAssembler:
    return AlertRecordAssembler(
        plant_repository=plant_repository,
        alert_rule_repository=alert_rule_repository,
    )


@alarm_module.register_dependency(RawDataService)
async def get_raw_data_service(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> TimeSeriesService:
    return TimeSeriesService(session=session.connection)
