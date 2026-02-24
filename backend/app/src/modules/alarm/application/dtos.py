from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from src.seedwork.domain.value_objects import GenericUUID

from ..domain.value_objects import AlertSeverity, EvaluationType, ConditionStrategy


@dataclass(kw_only=True)
class AlertRuleFormulaDto:
    sensor_tag_id: GenericUUID
    evaluation_type: EvaluationType
    operator: Literal["gt", "ge", "eq", "le", "lt"]
    value: float
    percentage: float = 0
    offset: int | None = None

    @property
    def operator_symbol(self) -> str:
        return {
            "gt": ">",
            "ge": ">=",
            "eq": "=",
            "le": "<=",
            "lt": "<",
        }[self.operator]


@dataclass(kw_only=True)
class AlertRuleDto:
    id: GenericUUID
    name: str
    alert_severity: AlertSeverity
    code: str
    description: str
    active: bool
    message: str
    auto_create_work_order: bool
    condition_strategy: ConditionStrategy
    required_consecutive_occurrences: int
    delay_between_notifications: int
    formulas: list[AlertRuleFormulaDto]


@dataclass(kw_only=True)
class ObservedValueDto:
    device_name: str | None
    data_type: str | None
    value: float | None


@dataclass(kw_only=True)
class AlertRecordDto:
    id: GenericUUID
    alert_severity: AlertSeverity
    message: str
    code: str
    plant_name: str | None
    observed_values: list[ObservedValueDto]
    timestamp: datetime
    acked: bool
    has_work_order: bool
    acked_at: datetime | None
    acked_by_name: str | None
    alert_rule_description: str | None
    acked_message: str | None


@dataclass(kw_only=True)
class PlantNotificationDto:
    id: GenericUUID
    email_notify: bool
    line_notify: bool


@dataclass(kw_only=True)
class AlertSeverityDto:
    name: str
    value: str


@dataclass(kw_only=True)
class DeviceDto:
    id: GenericUUID
    name: str
    plant_name: str
