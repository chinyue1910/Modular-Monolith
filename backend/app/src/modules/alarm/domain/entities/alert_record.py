from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..events import AlertRecordAcknowledgedEvent, AlertRecordCreatedEvent
from ..value_objects import Acknowledgment, AlertSeverity
from .observed_value import ObservedValue
from .work_order import WorkOrder


@dataclass(kw_only=True)
class AlertRecord(AggregateRoot):
    alert_rule_id: GenericUUID = field(metadata={"description": "告警規則"})
    timestamp: datetime = field(metadata={"description": "觸發時間"})
    code: str = field(metadata={"description": "告警代號"})
    message: str = field(metadata={"description": "告警訊息"})
    alert_severity: AlertSeverity = field(metadata={"description": "警報等級"})
    observed_values: list[ObservedValue] = field(metadata={"description": "數值"})
    ack: Acknowledgment | None = field(default=None, metadata={"description": "確認資訊"})
    work_orders: list[WorkOrder] = field(default_factory=list, metadata={"description": "事故工單"})

    @staticmethod
    def create(
        alert_rule_id: GenericUUID,
        timestamp: datetime,
        code: str,
        message: str,
        alert_severity: AlertSeverity,
        create_work_order: bool,
        observed_values: list[ObservedValue],
    ) -> "AlertRecord":
        alert_record = AlertRecord(
            alert_rule_id=alert_rule_id,
            timestamp=timestamp,
            code=code,
            message=message,
            alert_severity=alert_severity,
            observed_values=observed_values,
        )
        alert_record.register_event(
            AlertRecordCreatedEvent(
                aggregate_id=alert_record.id,
                aggregate_type=AlertRecord.__name__,
                event_type=AlertRecordCreatedEvent.__name__,
                code=alert_record.code,
                message=alert_record.message,
                create_work_order=create_work_order,
                trigger_sensor_tag_and_device_ids={
                    observed_value.sensor_tag.name: observed_value.sensor_tag.device_id
                    for observed_value in alert_record.observed_values
                    if observed_value.trigger
                    and observed_value.sensor_tag.name is not None
                    and observed_value.sensor_tag.device_id is not None
                },
            )
        )
        return alert_record

    def acknowledge(self, ack_by_id: GenericUUID, create_work_order: bool, message: str) -> None:
        self.ack = Acknowledgment(
            acknowledged_at=datetime.now(), acknowledged_by_id=ack_by_id, message=message
        )
        self.register_event(
            AlertRecordAcknowledgedEvent(
                aggregate_id=self.id,
                aggregate_type=AlertRecord.__name__,
                event_type=AlertRecordAcknowledgedEvent.__name__,
                code=self.code,
                message=self.message,
                create_work_order=create_work_order and len(self.work_orders) == 0,
                trigger_sensor_tag_and_device_ids={
                    observed_value.sensor_tag.name: observed_value.sensor_tag.device_id
                    for observed_value in self.observed_values
                    if observed_value.trigger
                    and observed_value.sensor_tag.name is not None
                    and observed_value.sensor_tag.device_id is not None
                },
                created_by_id=ack_by_id,
            )
        )
