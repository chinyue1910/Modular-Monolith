from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import AlertRule, Plant, AlertRecord
from .repositories import AlertRuleRepository, AlertRecordRepository
from .repositories import PlantRepository


class AccessPolicyService(DomainService):
    def __init__(
        self,
        plant_repository: PlantRepository,
        alert_rule_repository: AlertRuleRepository,
        alert_record_repository: AlertRecordRepository,
    ) -> None:
        self._plant_repository: PlantRepository = plant_repository
        self._alert_rule_repository: AlertRuleRepository = alert_rule_repository
        self._alert_record_repository: AlertRecordRepository = alert_record_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        if (plant := next((plant for plant in plants if plant.id == plant_id), None)) is None:
            raise EntityNotFoundException(
                repository_name=self._plant_repository.__class__.__name__, entity_id=plant_id
            )

        return plant

    async def can_access_alert_rule(
        self, alert_rule_id: GenericUUID, current_user_id: GenericUUID
    ) -> AlertRule:
        alert_rules = await self._alert_rule_repository.get_by_user_id(current_user_id)

        if (
            alert_rule := next(
                (alert_rule for alert_rule in alert_rules if alert_rule.id == alert_rule_id), None
            )
        ) is None:
            raise EntityNotFoundException(
                repository_name=self._alert_rule_repository.__class__.__name__,
                entity_id=alert_rule_id,
            )

        return alert_rule

    async def can_access_alert_record(
        self, alert_record_id: GenericUUID, current_user_id: GenericUUID
    ) -> AlertRecord:
        alert_records = await self._alert_record_repository.get_by_user_id(current_user_id)

        if (
            alert_record := next(
                (
                    alert_record
                    for alert_record in alert_records
                    if alert_record.id == alert_record_id
                ),
                None,
            )
        ) is None:
            raise EntityNotFoundException(
                repository_name=self._alert_record_repository.__class__.__name__,
                entity_id=alert_record_id,
            )

        return alert_record
