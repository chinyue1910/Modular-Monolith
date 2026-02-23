from ...domain.entities import AlertRule
from ...domain.repositories import AlertRuleRepository
from ...domain.value_objects import DeviationCriteria, ThresholdCriteria
from ..dtos import AlertRuleDto, AlertRuleFormulaDto


class AlertRuleAssembler:
    def __init__(self, alert_rule_repository: AlertRuleRepository) -> None:
        self._alert_rule_repository: AlertRuleRepository = alert_rule_repository

    async def to_dto(self, alert_rule: AlertRule) -> AlertRuleDto:
        return AlertRuleDto(
            id=alert_rule.id,
            name=alert_rule.name,
            alert_severity=alert_rule.alert_severity,
            code=alert_rule.code,
            description=alert_rule.description,
            active=alert_rule.active,
            message=alert_rule.message,
            auto_create_work_order=alert_rule.auto_create_work_order,
            condition_strategy=alert_rule.condition_strategy,
            required_consecutive_occurrences=alert_rule.notification_policy.required_consecutive_occurrences,
            delay_between_notifications=alert_rule.notification_policy.delay_between_notifications,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=condition.sensor_tag.id,
                    evaluation_type=condition.criteria_categorization.evaluation_type,
                    operator=condition.criteria_categorization.operator,
                    value=condition.criteria_categorization.value,
                    percentage=condition.criteria_categorization.percentage
                    if isinstance(condition.criteria_categorization, ThresholdCriteria)
                    else 0,
                    offset=condition.criteria_categorization.offset
                    if isinstance(condition.criteria_categorization, DeviationCriteria)
                    else None,
                )
                for condition in alert_rule.conditions
            ],
        )
