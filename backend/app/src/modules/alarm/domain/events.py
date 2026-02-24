from dataclasses import dataclass, field
from typing import Literal

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import AlertSeverity


@dataclass(kw_only=True)
class AlertRecordCreatedEvent(DomainEvent):
    code: str
    message: str
    create_work_order: bool
    trigger_sensor_tag_and_device_ids: dict[str, GenericUUID]


@dataclass(kw_only=True)
class AlertRecordAcknowledgedEvent(DomainEvent):
    code: str
    message: str
    create_work_order: bool
    trigger_sensor_tag_and_device_ids: dict[str, GenericUUID]


@dataclass(kw_only=True)
class AlertRuleTriggeredEvent(DomainEvent):
    plant_id: GenericUUID = field(metadata={"description": "案場ID"})
    alert_record_id: GenericUUID = field(metadata={"description": "警報紀錄ID"})
    alert_severity: AlertSeverity = field(metadata={"description": "警報等級"})
    notify_channels: list[Literal["email", "line", "notify"]] = field(
        metadata={"description": "通知渠道"}
    )
    notify_message: str = field(metadata={"description": "通知訊息"})
