from dataclasses import dataclass, field
from typing import Literal

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import (
    AlertSeverity,
    ConditionStrategy,
    NotificationPolicy,
    EvaluationType,
    ThresholdCriteria,
    DeviationCriteria,
)
from .condition import Condition


@dataclass(kw_only=True)
class AlertRule(AggregateRoot):
    plant_id: GenericUUID = field(metadata={"description": "廠區ID"})
    name: str = field(metadata={"description": "規則名稱"})
    code: str = field(metadata={"description": "告警代號"})
    message: str = field(metadata={"description": "告警訊息"})
    alert_severity: AlertSeverity = field(metadata={"description": "警報等級"})
    active: bool = field(default=True, metadata={"description": "是否啟用"})
    auto_create_work_order: bool = field(
        default=False, metadata={"description": "是否自動建立事故工單"}
    )
    condition_strategy: ConditionStrategy = field(metadata={"description": "條件策略"})
    conditions: list[Condition] = field(default_factory=list, metadata={"description": "條件"})
    notification_policy: NotificationPolicy = field(
        default_factory=NotificationPolicy, metadata={"description": "通知策略"}
    )

    @classmethod
    def create(
        cls,
        plant_id: GenericUUID,
        name: str,
        code: str,
        message: str,
        alert_severity: AlertSeverity,
        active: bool,
        auto_create_work_order: bool,
        condition_strategy: ConditionStrategy,
        required_consecutive_occurrences: int,
        delay_between_notifications: int,
    ) -> "AlertRule":
        return AlertRule(
            plant_id=plant_id,
            name=name,
            code=code,
            message=message,
            alert_severity=alert_severity,
            active=active,
            auto_create_work_order=auto_create_work_order,
            condition_strategy=condition_strategy,
            notification_policy=NotificationPolicy(
                required_consecutive_occurrences=required_consecutive_occurrences,
                delay_between_notifications=delay_between_notifications,
            ),
        )

    def update_rule(
        self,
        name: str,
        code: str,
        message: str,
        alert_severity: AlertSeverity,
        auto_create_work_order: bool,
    ) -> None:
        self.name = name
        self.code = code
        self.message = message
        self.alert_severity = alert_severity
        self.auto_create_work_order = auto_create_work_order

    def enable_rule(self) -> None:
        self.active = True

    def disable_rule(self) -> None:
        self.active = False

    def update_condition_strategy(self, condition_strategy: ConditionStrategy) -> None:
        self.condition_strategy = condition_strategy

    def add_condition(
        self,
        sensor_tag_id: GenericUUID,
        type: EvaluationType,
        operator: Literal["gt", "ge", "eq", "le", "lt"],
        value: float,
        percentage: float = 0,
        offset: int | None = None,
    ) -> None:
        match type:
            case EvaluationType.threshold:
                self.conditions.append(
                    Condition(
                        sensor_tag_id=sensor_tag_id,
                        criteria_categorization=ThresholdCriteria(
                            type=type, operator=operator, value=value, percentage=percentage
                        ),
                    )
                )
            case EvaluationType.deviation:
                assert offset is not None, "offset is required for deviation"
                self.conditions.append(
                    Condition(
                        sensor_tag_id=sensor_tag_id,
                        criteria_categorization=DeviationCriteria(
                            type=type, operator=operator, value=value, offset=offset
                        ),
                    )
                )

    def clear_conditions(self) -> None:
        self.conditions = []

    def update_notification_policy(
        self,
        required_consecutive_occurrences: int,
        delay_between_notifications: int,
    ) -> None:
        self.notification_policy = NotificationPolicy(
            required_consecutive_occurrences=required_consecutive_occurrences,
            delay_between_notifications=delay_between_notifications,
        )
