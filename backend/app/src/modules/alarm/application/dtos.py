from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from src.modules.work_order.domain.value_objects import WorkOrderStatus
from src.seedwork.domain.value_objects import GenericUUID

from ..domain.value_objects import AlertSeverity, EvaluationType


@dataclass(kw_only=True)
class AlertRuleDto:
    id: GenericUUID
    name: str
    alert_severity: AlertSeverity
    code: str
    description: str
    active: bool


@dataclass(kw_only=True)
class ObservedValueDto:
    device_name: str | None
    data_type: str | None
    value: float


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
    work_order_status: WorkOrderStatus | None
    acked_at: datetime | None
    acked_by_name: str | None
    alert_rule_description: str | None
    acked_message: str | None


@dataclass(kw_only=True)
class AlertRuleFormulaDto:
    sensor_tag_id: GenericUUID
    evaluation_type: EvaluationType
    operator: Literal["gt", "ge", "eq", "le", "lt"]
    value: float
    percentage: float = 0
    offset: int | None = None
