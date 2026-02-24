from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from src.modules.alarm.application import alarm_module
from src.modules.shared.application.providers import CacheProvider
from src.seedwork.application.commands import Command

from ...domain.entities import AlertRecord, ObservedValue
from ...domain.events import AlertRuleTriggeredEvent
from ...domain.repositories import AlertRecordRepository, AlertRuleRepository, PlantRepository
from ..services import RawDataService


@dataclass(kw_only=True)
class CheckAlertRulesCommand(Command): ...


@alarm_module.register_handler(CheckAlertRulesCommand)
async def check_alert_rules(
    alert_rule_repository: AlertRuleRepository,
    alert_record_repository: AlertRecordRepository,
    plant_repository: PlantRepository,
    raw_data_service: RawDataService,
    cache_provider: CacheProvider,
) -> None:
    alert_rules = await alert_rule_repository.get_all()

    for alert_rule in alert_rules:
        assert (plant := await plant_repository.get_by_id(alert_rule.plant_id)) is not None

        if not alert_rule.active:
            continue

        latest_values = await raw_data_service.get_latest_values(
            [condition.sensor_tag.id for condition in alert_rule.conditions]
        )

        if not alert_rule.is_trigger(latest_values):
            cache_provider.delete(f"alert_rule:{alert_rule.id}:count")
            continue

        if (current_count := cache_provider.increment(f"alert_rule:{alert_rule.id}:count")) == 1:
            cache_provider.expire(
                f"alert_rule:{alert_rule.id}:count",
                alert_rule.notification_policy.delay_between_notifications * 60,
            )

        if current_count < alert_rule.notification_policy.required_consecutive_occurrences:
            continue

        if not cache_provider.set_value(
            f"alert_rule:{alert_rule.id}:lock",
            "1",
            expire=alert_rule.notification_policy.delay_between_notifications * 60,
            nx=True,
        ):
            continue

        alert_record = AlertRecord.create(
            alert_rule_id=alert_rule.id,
            timestamp=datetime.now(),
            code=alert_rule.code,
            message=alert_rule.message,
            alert_severity=alert_rule.alert_severity,
            create_work_order=alert_rule.auto_create_work_order,
            observed_values=[
                ObservedValue.create(
                    sensor_tag_id=condition.sensor_tag.id,
                    value=latest_values[condition.sensor_tag.id][-1],
                    trigger=condition.evaluate(latest_values),
                )
                for condition in alert_rule.conditions
            ],
        )
        await alert_record_repository.add(alert_record)

        notify_channels: list[Literal["email", "line", "notify"]] = ["notify"]
        if plant.notification.channels:
            notify_channels.extend(plant.notification.channels)

        alert_rule.register_event(
            AlertRuleTriggeredEvent(
                aggregate_id=alert_rule.id,
                aggregate_type=alert_rule.__class__.__name__,
                event_type=AlertRuleTriggeredEvent.__name__,
                plant_id=plant.id,
                alert_record_id=alert_record.id,
                alert_severity=alert_rule.alert_severity,
                notify_channels=notify_channels,
                notify_message=alert_rule.message,
            )
        )
