from ...domain.entities import AlertRecord
from ...domain.repositories import AlertRuleRepository, PlantRepository
from ..dtos import AlertRecordDto, ObservedValueDto


class AlertRecordAssembler:
    def __init__(
        self, plant_repository: PlantRepository, alert_rule_repository: AlertRuleRepository
    ) -> None:
        self._plant_repository: PlantRepository = plant_repository
        self._alert_rule_repository: AlertRuleRepository = alert_rule_repository

    async def to_dto(self, alert_record: AlertRecord) -> AlertRecordDto:
        assert (
            alert_rule := await self._alert_rule_repository.get_by_id(
                alert_record.alert_rule_id, skip_filter=True
            )
        ) is not None

        assert (plant := await self._plant_repository.get_by_id(alert_rule.plant_id)) is not None

        return AlertRecordDto(
            id=alert_record.id,
            alert_severity=alert_record.alert_severity,
            message=alert_record.message,
            code=alert_record.code,
            plant_name=plant.name,
            observed_values=[
                ObservedValueDto(
                    device_name=observed_value.sensor_tag.device_name,
                    data_type=observed_value.sensor_tag.data_type,
                    value=observed_value.value,
                )
                for observed_value in alert_record.observed_values
            ],
            timestamp=alert_record.timestamp,
            acked=bool(alert_record.ack),
            has_work_order=len(alert_record.work_orders) > 0,
            acked_at=alert_record.ack.acknowledged_at if alert_record.ack else None,
            acked_by_name=alert_record.ack.acknowledged_by_name if alert_record.ack else None,
            alert_rule_description=alert_rule.description,
            acked_message=alert_record.ack.message if alert_record.ack else None,
        )
