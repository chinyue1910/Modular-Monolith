from dataclasses import dataclass, field

from src.modules.alarm.application import alarm_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.entities import AlertRule, Condition
from ...domain.repositories import AlertRuleRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import AlertSeverity, ConditionStrategy
from ..dtos import AlertRuleFormulaDto
from ..services import RawDataService


@dataclass(kw_only=True)
class CheckAlertRuleCommand(Command): ...


@alarm_module.register_handler(CheckAlertRuleCommand)
async def check_alert_rule(
    alert_rule_repository: AlertRuleRepository, raw_data_service: RawDataService
) -> None:
    alert_rules = await alert_rule_repository.get_all()

    for alert_rule in alert_rules:
        if not alert_rule.active:
            continue

        latest_values = await raw_data_service.get_latest_value(
            [condition.sensor_tag.id for condition in alert_rule.conditions]
        )
